"""功能自动化测试：内容库、认证、开局、推进、结局、图鉴、筛选分页与危险操作。"""
import random

from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from game.data.choices import CHOICES
from game.engine import _build_pending_choice, choose_life_option, create_life, step_life
from game.models import Ending, EndingUnlock, Event, LifeArchive, Talent


class ContentLibraryTests(TestCase):
    def test_content_scale_meets_requirement(self):
        self.assertGreaterEqual(Talent.objects.count(), 6)
        self.assertGreaterEqual(Event.objects.count(), 80)
        self.assertGreaterEqual(Ending.objects.count(), 30)
        self.assertGreaterEqual(Ending.objects.filter(hidden=True).count(), 1)
        self.assertGreaterEqual(Event.objects.filter(fixed_age__isnull=False).count(), 8)

    def test_condition_matcher_and_ending_determinism(self):
        user = User.objects.create_user("tester", password="pass12345")
        archive = create_life(
            user, "确定性测试",
            ["t_beauty", "t_memory", "t_lucky"],
            {"charm": 3, "intellect": 4, "constitution": 3, "family": 3, "happiness": 3, "luck": 4},
        )
        rng = random.Random(2026)
        for _ in range(300):
            if archive.status != "running":
                break
            if archive.pending_choice:
                keys = [opt["key"] for opt in archive.pending_choice["options"]]
                choose_life_option(archive, rng.choice(keys), rng=random.Random(rng.randint(0, 10 ** 8)))
            else:
                step_life(archive, years=1, rng=random.Random(rng.randint(0, 10 ** 8)))
        self.assertEqual(archive.status, "finished")
        self.assertGreater(archive.choice_count, 5)
        self.assertIsNotNone(archive.ending)
        self.assertTrue(archive.summary)
        self.assertTrue(archive.summary_source)
        self.assertIn(archive.nickname, archive.summary)
        self.assertEqual(EndingUnlock.objects.filter(user=user, ending=archive.ending).count(), 1)


class WebFlowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user("alice", password="AlicePass123!")

    def test_guest_pages_open_without_login_and_login_page_auto_modal(self):
        for url in ("game:start", "game:codex", "game:archives", "game:leaderboard"):
            resp = self.client.get(reverse(url))
            self.assertEqual(resp.status_code, 200)
            self.assertNotContains(resp, 'modal-backdrop is-open')
        resp = self.client.get(reverse("game:login") + "?reason=rank")
        self.assertContains(resp, 'id="login-modal"')
        self.assertContains(resp, "is-open")
        self.assertContains(resp, "排行榜")

    def _start_via_web(self, nickname):
        return self.client.post(reverse("game:start"), {
            "nickname": nickname, "talents": ["t_beauty", "t_memory", "t_lucky"],
            "attr_charm": 4, "attr_intellect": 4, "attr_constitution": 3,
            "attr_family": 3, "attr_happiness": 3, "attr_luck": 3,
        })

    def test_guest_play_claim_on_register_and_ranking(self):
        good = self._start_via_web("游客小明")
        self.assertEqual(good.status_code, 302)
        archive = LifeArchive.objects.get(nickname="游客小明")
        self.assertIsNone(archive.user)
        self.assertTrue(archive.guest_key)
        self.assertFalse(archive.is_public)

        # 其他浏览器会话不能访问该游客的存档与结算页
        stranger = Client()
        self.assertEqual(stranger.get(reverse("game:play", args=[archive.pk])).status_code, 404)
        self.assertEqual(stranger.get(reverse("game:archive_detail", args=[archive.pk])).status_code, 404)

        # 一键走完：游客可看结局与图鉴，但不上榜
        self.client.post(reverse("game:step", args=[archive.pk]), {"years": 100})
        result = self.client.get(reverse("game:result", args=[archive.pk]))
        self.assertContains(result, "游客成绩暂存中")
        self.assertContains(result, "注册新账号上榜")
        self.assertContains(self.client.get(reverse("game:codex")), "1")
        board = self.client.get(reverse("game:leaderboard"))
        self.assertContains(board, "等待上榜")

        # 注册新账号后自动认领，并回到结算页
        next_url = f"{reverse('game:result', args=[archive.pk])}?claim=1"
        reg = self.client.post(reverse("game:register"), {
            "username": "guest_turned_player", "password1": "GuestPass123!", "password2": "GuestPass123!",
            "next": next_url,
        })
        self.assertEqual(reg.status_code, 302)
        self.assertEqual(reg["Location"], next_url)
        user = User.objects.get(username="guest_turned_player")
        archive.refresh_from_db()
        self.assertEqual(archive.user_id, user.id)
        self.assertEqual(archive.guest_key, "")
        self.assertTrue(archive.is_public)
        self.assertEqual(EndingUnlock.objects.filter(user=user, ending=archive.ending).count(), 1)
        result_after = self.client.get(next_url)
        self.assertContains(result_after, "已公开参与排行榜")
        # 排行榜最长寿维度包含该用户名
        self.assertContains(self.client.get(reverse("game:leaderboard")), user.username)

    def test_guest_login_claim_merges_unlocks_and_keeps_ownership_safe(self):
        ending = Ending.objects.first()
        EndingUnlock.objects.create(user=self.user, ending=ending)
        self._start_via_web("游客一号")
        a1 = LifeArchive.objects.get(nickname="游客一号")
        # 另一游客会话不受影响
        other = Client()
        other.post(reverse("game:start"), {
            "nickname": "别人家的孩子", "talents": ["t_beauty", "t_memory", "t_lucky"],
            "attr_charm": 4, "attr_intellect": 4, "attr_constitution": 3,
            "attr_family": 3, "attr_happiness": 3, "attr_luck": 3,
        })
        other_archive = LifeArchive.objects.get(nickname="别人家的孩子")
        self.client.post(reverse("game:step", args=[a1.pk]), {"years": 100})

        # 登录已有账号后认领当前游客会话，但不会认领别人的游客存档
        resp = self.client.post(reverse("game:login"), {
            "username": "alice", "password": "AlicePass123!",
            "next": reverse("game:leaderboard"),
        })
        self.assertEqual(resp.status_code, 302)
        a1.refresh_from_db()
        other_archive.refresh_from_db()
        self.assertEqual(a1.user_id, self.user.id)
        self.assertTrue(a1.is_public)
        self.assertIsNone(other_archive.user_id)
        self.assertEqual(EndingUnlock.objects.filter(user=self.user, ending=ending).count(), 1)
        # 登录后仍不能访问他人未认领的游客存档
        self.assertEqual(self.client.get(reverse("game:play", args=[other_archive.pk])).status_code, 404)

    def test_register_flow(self):
        resp = self.client.post(reverse("game:register"), {
            "username": "bob", "email": "bob@example.com",
            "password1": "BobPass987!", "password2": "BobPass987!",
        })
        self.assertEqual(resp.status_code, 302)
        self.assertTrue(User.objects.filter(username="bob").exists())

    def test_start_validation_and_play_step(self):
        self.client.force_login(self.user)
        bad = self.client.post(reverse("game:start"), {
            "nickname": "测试", "talents": ["t_beauty"],
            "attr_charm": 4, "attr_intellect": 4, "attr_constitution": 3,
            "attr_family": 3, "attr_happiness": 3, "attr_luck": 3,
        })
        self.assertEqual(bad.status_code, 200)
        self.assertContains(bad, "请选择恰好 3 项不同的天赋")
        good = self.client.post(reverse("game:start"), {
            "nickname": "小明", "talents": ["t_beauty", "t_memory", "t_lucky"],
            "attr_charm": 4, "attr_intellect": 4, "attr_constitution": 3,
            "attr_family": 3, "attr_happiness": 3, "attr_luck": 3,
        })
        archive = LifeArchive.objects.get(nickname="小明")
        self.assertEqual(good.status_code, 302)
        self.assertEqual(good["Location"], reverse("game:play", args=[archive.pk]))
        resp = self.client.get(reverse("game:play", args=[archive.pk]))
        self.assertContains(resp, "推进一年")
        self.assertEqual(archive.talent_names, ["天生丽质", "过目不忘", "命中注定"])
        # 天赋展示必须是中文名而非 t_xxx 编码
        for t in Talent.objects.filter(code__in=archive.talents):
            self.assertContains(resp, f'<span class="chip">{t.name}</span>')
        self.assertNotContains(resp, '<span class="chip">t_')
        step = self.client.post(reverse("game:step", args=[archive.pk]), {"years": 1})
        self.assertEqual(step.status_code, 302)
        archive.refresh_from_db()
        self.assertEqual(archive.age, 1)
        self.assertGreaterEqual(len(archive.events_log), 2)

    def test_finish_and_ai_summary_regeneration(self):
        self.client.force_login(self.user)
        archive = create_life(
            self.user, "阿星", ["t_chosen", "t_memory", "t_iron"],
            {"charm": 3, "intellect": 4, "constitution": 4, "family": 3, "happiness": 3, "luck": 3},
        )
        resp = self.client.post(reverse("game:step", args=[archive.pk]), {"years": 100})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp["Location"], reverse("game:result", args=[archive.pk]))
        archive.refresh_from_db()
        self.assertEqual(archive.status, "finished")
        self.assertIn(archive.ending.name, archive.summary)
        primary = archive.anime_match.get("primary", {})
        self.assertTrue(primary.get("name"))
        self.assertTrue(primary.get("anime"))
        self.assertGreaterEqual(primary.get("similarity", 0), 62)
        self.assertEqual(len(archive.anime_match.get("alternates", [])), 2)
        result = self.client.get(reverse("game:result", args=[archive.pk]))
        self.assertContains(result, "与你人生经历相似的名人")
        self.assertContains(result, primary["name"])
        self.assertContains(result, f"《{primary['anime']}》")
        codex = self.client.get(reverse("game:codex"))
        self.assertContains(codex, "完成度")
        self.assertEqual(EndingUnlock.objects.filter(user=self.user).count(), 1)
        self.assertContains(self.client.get(reverse("game:leaderboard")), "最长寿")

    def test_filter_pagination_preserves_query_params(self):
        self.client.force_login(self.user)
        for i in range(14):
            create_life(self.user, f"角色{i}", ["t_beauty", "t_memory", "t_lucky"],
                        {"charm": 4, "intellect": 4, "constitution": 3,
                         "family": 3, "happiness": 3, "luck": 3})
        resp = self.client.get(reverse("game:archives") + "?status=running&q=%E8%A7%92%E8%89%B2")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "status=running")
        self.assertContains(resp, "page=2")
        self.assertNotContains(resp, "%5B%27running%27%5D")
        codex = self.client.get(reverse("game:codex") + "?q=%E4%B8%80")
        self.assertEqual(codex.status_code, 200)
        self.assertContains(codex, "q=%E4%B8%80")
        self.assertContains(codex, "page=2")
        self.assertNotContains(codex, "%5B%27%E4%B8%80%27%5D")

    def test_delete_requires_post_and_confirm(self):
        self.client.force_login(self.user)
        archive = create_life(self.user, "待删除", ["t_beauty", "t_memory", "t_lucky"],
                              {"charm": 4, "intellect": 4, "constitution": 3,
                               "family": 3, "happiness": 3, "luck": 3})
        url = reverse("game:archive_delete", args=[archive.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertEqual(self.client.post(url, {}).status_code, 302)
        self.assertTrue(LifeArchive.objects.filter(pk=archive.pk).exists())
        self.client.post(url, {"confirm": "on"})
        self.assertFalse(LifeArchive.objects.filter(pk=archive.pk).exists())

    def test_admin_skin_switch(self):
        self.client.force_login(self.user)
        self.user.is_staff = True
        self.user.is_superuser = True
        self.user.save()
        resp = self.client.get(reverse("admin_theme_switch", args=["black"]))
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.cookies["admin_skin"].value, "black")
        self.client.cookies["admin_skin"] = "black"
        admin = self.client.get("/admin/")
        self.assertEqual(admin.status_code, 200)
        self.assertContains(admin, "theme/black.css")
        self.assertContains(admin, "/admin/theme/black/")


class LifeChoiceTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user("chooser", password="ChoosePass123!")

    def _make_archive(self):
        return create_life(
            self.user, "自选人生", ["t_beauty", "t_memory", "t_lucky"],
            {"charm": 3, "intellect": 4, "constitution": 3, "family": 3, "happiness": 3, "luck": 4},
        )

    def test_crossroad_pauses_until_player_chooses(self):
        archive = self._make_archive()
        for _ in range(20):
            step_life(archive, years=1, rng=random.Random(archive.age))
            if archive.pending_choice:
                break
        self.assertTrue(archive.pending_choice)
        self.assertGreaterEqual(len(archive.pending_choice["options"]), 2)
        age_at_pause = archive.age

        # 未做选择时继续 step_life 不会推进年龄
        step_life(archive, years=5)
        self.assertEqual(archive.age, age_at_pause)
        self.assertTrue(archive.pending_choice)

        # 非法选项不会生效
        with self.assertRaises(ValueError):
            choose_life_option(archive, "ZZ")

        opt = archive.pending_choice["options"][0]
        money_before = archive.money
        chosen_label = opt["label"]
        archive, entry, finished = choose_life_option(archive, opt["key"])
        self.assertFalse(finished)
        self.assertFalse(archive.pending_choice)
        self.assertEqual(archive.choice_count, 1)
        self.assertEqual(entry["type"], "choice")
        self.assertIn(chosen_label, entry["title"])
        expected_money = money_before + int(opt["effects"].get("money", 0))
        self.assertEqual(archive.money, expected_money)

    def test_conditional_option_gating(self):
        toy = next(item for item in CHOICES if item["code"] == "c_toy4")
        archive = self._make_archive()
        archive.money = 1000
        low_state = {"attrs": archive.attrs, "initial_attrs": archive.initial_attrs,
                     "money": 1000, "age": 4, "tags": set(), "event_codes": set(), "key_events": 0}
        low_keys = [o["key"] for o in _build_pending_choice(toy, archive, low_state)["options"]]
        self.assertNotIn("D", low_keys)

        low_state["money"] = 80000
        high_keys = [o["key"] for o in _build_pending_choice(toy, archive, low_state)["options"]]
        self.assertIn("D", high_keys)

    def test_web_choice_flow_ownership_and_step_stop(self):
        self.client.force_login(self.user)
        archive = self._make_archive()
        # 快进到第一次出现岔路（快进 30 年必然跨过 4/8/11 岁固定岔路并停下）
        self.client.post(reverse("game:step", args=[archive.pk]), {"years": 30})
        archive.refresh_from_db()
        self.assertTrue(archive.pending_choice)
        self.assertIsNotNone(archive.pending_choice["age"])
        play_resp = self.client.get(reverse("game:play", args=[archive.pk]))
        self.assertContains(play_resp, "人生岔路口")
        self.assertContains(play_resp, archive.pending_choice["title"])
        # 抉择卡片不展示属性/资产/标签数值预览，让玩家放心凭心意选择
        self.assertNotContains(play_resp, 'class="effect-line choice-effects"')
        self.assertContains(play_resp, "数值收益已隐藏")

        # 他人不能替这局做选择
        stranger = Client()
        self.assertEqual(
            stranger.post(reverse("game:choose", args=[archive.pk]), {"option_key": "A"}).status_code,
            404,
        )
        # 选择接口仅支持 POST
        self.assertEqual(self.client.get(reverse("game:choose", args=[archive.pk])).status_code, 405)
        # 未推进到岔路或无 pending 时重复提交安全处理
        self.client.post(reverse("game:choose", args=[archive.pk]), {"option_key": archive.pending_choice["options"][0]["key"]})
        archive.refresh_from_db()
        self.assertFalse(archive.pending_choice)
        self.assertEqual(archive.choice_count, 1)
        repeat = self.client.post(reverse("game:choose", args=[archive.pk]), {"option_key": "A"}, follow=True)
        self.assertContains(repeat, "当前存档没有待抉择的人生岔路")

        # 一路由玩家选择直至人生落幕，抉择记录进入总结与轨迹详情
        for _ in range(150):
            archive.refresh_from_db()
            if archive.status != "running":
                break
            if archive.pending_choice:
                self.client.post(reverse("game:choose", args=[archive.pk]),
                                 {"option_key": archive.pending_choice["options"][0]["key"]})
            else:
                self.client.post(reverse("game:step", args=[archive.pk]), {"years": 5})
        archive.refresh_from_db()
        self.assertEqual(archive.status, "finished")
        self.assertGreater(archive.choice_count, 5)
        self.assertIn("你选择了", archive.summary)
        detail = self.client.get(reverse("game:archive_detail", args=[archive.pk]))
        self.assertContains(detail, "我的抉择")


class MultiDeviceUXTests(TestCase):
    """多设备适配的模板与交互结构回归测试。"""

    def _start_payload(self):
        codes = list(Talent.objects.values_list("code", flat=True)[:3])
        payload = {
            "nickname": "多端测试员",
            "talents": codes,
            "attr_charm": 4, "attr_intellect": 4, "attr_constitution": 3,
            "attr_family": 3, "attr_happiness": 3, "attr_luck": 3,
        }
        return payload

    def test_start_initial_values_render_and_sum_20(self):
        import re
        resp = self.client.get(reverse("game:start"))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode()
        pairs = re.findall(r'name="(attr_\w+)"[^>]*value="(\d+)"', html)
        self.assertEqual(len(pairs), 6)
        self.assertEqual(sum(int(v) for _, v in pairs), 20)
        self.assertContains(resp, 'id="attr-random"')
        self.assertContains(resp, 'id="talent-random"')
        self.assertEqual(html.count("data-step="), 12)

    def test_mobile_bottom_bar_visibility_and_card_table_markup(self):
        resp = self.client.post(reverse("game:start"), self._start_payload(), follow=True)
        archive = LifeArchive.objects.get(nickname="多端测试员")
        play_html = resp.content.decode()
        self.assertIn('class="mobile-play-bar"', play_html)
        self.assertIn("sidebar-step-controls", play_html)

        # 快进到岔路后，底部推进栏不再渲染，避免遮挡抉择卡片
        self.client.post(reverse("game:step", args=[archive.pk]), {"years": 30})
        archive.refresh_from_db()
        if archive.pending_choice:
            play_html = self.client.get(reverse("game:play", args=[archive.pk])).content.decode()
            self.assertIn("has-crossroad", play_html)
            self.assertNotIn('class="mobile-play-bar"', play_html)

        arch_html = self.client.get(reverse("game:archives")).content.decode()
        self.assertIn("card-table", arch_html)
        self.assertIn('data-label="操作"', arch_html)
        lb_html = self.client.get(reverse("game:leaderboard")).content.decode()
        self.assertIn('class="table-wrap"', lb_html)
