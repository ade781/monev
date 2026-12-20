import os
import sys
import unittest
from datetime import datetime, timezone, timedelta

# Tambahkan root direktori ke path
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import monev_bot

class TestMonevCore(unittest.TestCase):
    def test_safe_markdown(self):
        """Uji sanitasi teks markdown telegram"""
        raw = "Testing_text_with_underscore and `backticks`   multiple   spaces."
        cleaned = monev_bot.safe_markdown(raw)
        self.assertNotIn("_", cleaned)
        self.assertNotIn("`", cleaned)
        self.assertIn("'", cleaned)

        # Uji truncation
        truncated = monev_bot.safe_markdown("A" * 100, max_len=20)
        self.assertTrue(truncated.endswith("..."))
        self.assertLessEqual(len(truncated), 23)

    def test_wrap_url(self):
        """Uji pembungkusan URL proxy"""
        target = "https://maganghub.kemnaker.go.id/api/naco/login"
        
        # Simpan env lama
        old_proxy = os.environ.get("CLOUDFLARE_WORKER_URL")
        try:
            # Tanpa proxy
            os.environ["CLOUDFLARE_WORKER_URL"] = ""
            self.assertEqual(monev_bot.wrap_url(target), target)

            # Dengan proxy
            os.environ["CLOUDFLARE_WORKER_URL"] = "https://proxy.example.workers.dev"
            wrapped = monev_bot.wrap_url(target)
            self.assertTrue(wrapped.startswith("https://proxy.example.workers.dev/?url="))

            # Tidak double wrap
            double_wrapped = monev_bot.wrap_url(wrapped)
            self.assertEqual(wrapped, double_wrapped)
        finally:
            if old_proxy is not None:
                os.environ["CLOUDFLARE_WORKER_URL"] = old_proxy
            else:
                os.environ.pop("CLOUDFLARE_WORKER_URL", None)

    def test_jittered_coordinates(self):
        """Uji deviasi koordinat GPS jitter"""
        lat, long = monev_bot.get_jittered_coordinates()
        self.assertAlmostEqual(lat, monev_bot.OFFICE_LAT, delta=0.0003)
        self.assertAlmostEqual(long, monev_bot.OFFICE_LONG, delta=0.0003)

    def test_debounce_lock(self):
        """Uji mekanisme debounce penguncian trigger"""
        trigger_name = "test_unit_lock_action"
        # Panggilan pertama harus diizinkan
        allowed1 = monev_bot.check_and_lock_trigger(trigger_name, window_seconds=60, force=True)
        self.assertTrue(allowed1)

        # Panggilan kedua dalam window 60s tanpa force harus ditolak
        allowed2 = monev_bot.check_and_lock_trigger(trigger_name, window_seconds=60, force=False)
        self.assertFalse(allowed2)

        # Panggilan ketiga dengan force=True harus diizinkan kembali
        allowed3 = monev_bot.check_and_lock_trigger(trigger_name, window_seconds=60, force=True)
        self.assertTrue(allowed3)

    def test_template_collection(self):
        """Uji struktur template kegiatan"""
        templates = monev_bot.muat_semua_template()
        self.assertIsInstance(templates, list)
        self.assertGreaterEqual(len(templates), 1)

        first = templates[0]
        self.assertIn("id", first)
        self.assertIn("category", first)
        self.assertIn("activity", first)
        self.assertIn("learning", first)
        self.assertIn("obstacles", first)

    def test_extract_activity_snippet(self):
        """Uji ekstraksi cuplikan 8-12 kata kegiatan monev"""
        short_text = "Mengerjakan tugas operasional unit kerja."
        self.assertEqual(monev_bot.extract_activity_snippet(short_text, max_words=12), short_text)

        long_text = "Satu dua tiga empat lima enam tujuh delapan sembilan sepuluh sebelas dua belas tiga belas empat belas"
        snip = monev_bot.extract_activity_snippet(long_text, max_words=12)
        self.assertTrue(snip.endswith("..."))
        # 12 kata + trailing ellipsis dihitung
        words = snip.replace("...", "").split()
        self.assertEqual(len(words), 12)

    def test_safe_cookie_jar(self):
        """Uji SafeCookieJar memfilter cookie acw_tc WAF"""
        import http.cookiejar
        jar = monev_bot.SafeCookieJar()
        
        c_waf = http.cookiejar.Cookie(
            version=0, name="acw_tc", value="secret123", port=None, port_specified=False,
            domain="kemnaker.go.id", domain_specified=True, domain_initial_dot=False,
            path="/", path_specified=True, secure=True, expires=None, discard=False,
            comment=None, comment_url=None, rest={}
        )
        c_normal = http.cookiejar.Cookie(
            version=0, name="session_token", value="valid456", port=None, port_specified=False,
            domain="kemnaker.go.id", domain_specified=True, domain_initial_dot=False,
            path="/", path_specified=True, secure=True, expires=None, discard=False,
            comment=None, comment_url=None, rest={}
        )
        jar.set_cookie(c_waf)
        jar.set_cookie(c_normal)
        
        cookie_names = [c.name for c in jar]
        self.assertNotIn("acw_tc", cookie_names)
        self.assertIn("session_token", cookie_names)

    def test_template_stock_and_themes(self):
        """Uji stok 90 template, pasangan templates_2.json, dan fokus pengembangan aplikasi"""
        templates = monev_bot.muat_semua_template()
        self.assertEqual(len(templates), 90)
        
        # Seluruh template harus memiliki ID unik dan non-empty fields
        ids = [t["id"] for t in templates]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(min(ids), 18)
        self.assertEqual(max(ids), 107)
        
        for t in templates:
            self.assertTrue(len(t["activity"]) > 80)
            self.assertTrue(len(t["learning"]) > 40)
            self.assertTrue(len(t["obstacles"]) > 40)
            # Pastikan kategori relevan dengan engineering/pengembangan web
            self.assertIn(t["category"], [
                "security", "ui_ux", "qr_scanner", "backend_api", "master_data",
                "frontend_features", "performance", "realtime_features", "testing_qa",
                "database_migration", "api_documentation", "backup_routine", "authorization_rbac",
                "image_compression", "offline_sync", "logging_monitoring", "healthcheck_system",
                "pwa_offline", "data_analytics", "security_audit", "automated_testing",
                "geofencing_validation", "bulk_management", "error_telemetry", "pwa_push_notification",
                "data_export_excel", "form_validation_advanced", "search_indexing", "theme_customization",
                "camera_scanner_enhancement", "database_optimization", "api_rate_limiting",
                "frontend_routing_guards", "responsive_layout_stepper", "data_security_encryption",
                "pdf_export_formatting", "performance_image_lazyload", "ci_cd_automation",
                "notification_sound_alerts", "csv_data_importer", "gps_offline_caching",
                "accessibility_wcag", "signature_pad_enhancement", "data_sync_conflict_resolution",
                "bundle_optimization_treeshaking", "dark_mode_theming", "input_sanitization_xss",
                "service_worker_lifecycle",
                "acms_personnel_stkp", "acms_structural_roles", "acms_profile_access",
                "acms_fleet_readiness", "acms_watchroom_facility", "acms_shift_roster",
                "acms_leave_quota", "acms_auto_eviction", "acms_daily_logbook",
                "acms_incident_reporting", "acms_pdf_report_engine", "acms_digital_signature_pdf",
                "acms_dry_unification", "acms_safe_lazy_error", "acms_form_performance",
                "acms_ui_cleanup", "acms_feedback_toast", "acms_mobile_layout",
                "acms_sandbox_qa", "acms_qa_documentation", "acms_build_verification",
                "skyapar_inventory", "skyapar_inspection_sync",
                "skycare_architecture", "skycare_design_system", "skycare_export_security",
                "botskytrax_survey_cli", "botskytrax_validation_vote",
                "pelaporan_dashdua_ui", "monev_automation_sync",
                "acms_handover_checklist", "acms_hydrant_inspection", "acms_training_drill_log",
                "acms_equipment_maintenance", "skyapar_qr_batch_export", "skycare_analytics_sla",
                "skycare_notification_webhook", "botskytrax_retry_resilience",
                "monev_template_analytics", "pelaporan_pdf_archive"
            ])

        # Sisa template belum terpakai harus tepat 90
        _, sisa, total = monev_bot.ambil_template_belum_terpakai()
        self.assertEqual(sisa, 90)
        self.assertEqual(total, 90)

        # Uji 40 template pasangan di templates_2.json (ID 68-107) berbeda redaksi dari Akun 1
        templates_2 = monev_bot.muat_semua_template_2()
        self.assertEqual(len(templates_2), 40)
        map_1 = {t["id"]: t for t in templates}
        for t2 in templates_2:
            self.assertIn(t2["id"], map_1)
            self.assertNotEqual(t2["activity"], map_1[t2["id"]]["activity"])
            self.assertTrue(len(t2["activity"]) > 80)
            self.assertTrue(len(t2["learning"]) > 40)
            self.assertTrue(len(t2["obstacles"]) > 40)

        # Uji resolusi pasangan & fallback
        self.assertEqual(monev_bot.ambil_template_pasangan(map_1[68])["activity"], templates_2[0]["activity"])
        self.assertEqual(monev_bot.ambil_template_pasangan(map_1[18])["activity"], map_1[18]["activity"])

    def test_weekend_auto_monev_skip(self):
        """Uji auto-monev, status, dan pengingat melewati eksekusi di hari Sabtu dan Minggu tanpa mengirim apapun ke Telegram"""
        from unittest.mock import patch
        
        # Simulasi hari Sabtu (2026-09-26)
        saturday = datetime(2026, 9, 26, 15, 0, 0, tzinfo=monev_bot.WIB)
        with patch("monev_bot.datetime") as mock_dt, patch("monev_bot.kirim_telegram") as mock_tg:
            mock_dt.now.return_value = saturday
            mock_dt.side_effect = lambda *args, **kw: datetime(*args, **kw)
            
            # 1. Main auto-monev
            res_main = monev_bot.main(force=False, notify_telegram=True)
            self.assertEqual(res_main["status"], "weekend_skipped")
            self.assertIn("akhir pekan", res_main["message"].lower())
            
            # 2. Status harian
            res_status = monev_bot.kirim_status_harian(waktu_label="pagi")
            self.assertEqual(res_status["status"], "weekend_skipped")
            
            # 3. Pengingat monev
            res_reminder = monev_bot.kirim_pengingat_monev()
            self.assertEqual(res_reminder["status"], "weekend_skipped")
            
            # Pastikan sama sekali TIDAK ADA pengiriman pesan Telegram di akhir pekan
            mock_tg.assert_not_called()

    def test_secondary_account_token_isolation_and_sync(self):
        """Uji isolasi file cache token per username dan sync akun ke-2"""
        from unittest.mock import patch

        f1 = monev_bot._token_cache_file(monev_bot.KEMNAKER_USERNAME)
        f2 = monev_bot._token_cache_file("user2@example.com")
        self.assertNotEqual(f1, f2)

        # Tanpa KEMNAKER_USERNAME_2, harus mengembalikan string kosong
        old_u2 = os.environ.pop("KEMNAKER_USERNAME_2", None)
        old_p2 = os.environ.pop("KEMNAKER_PASSWORD_2", None)
        old_mod_u2 = monev_bot.KEMNAKER_USERNAME_2
        old_mod_p2 = monev_bot.KEMNAKER_PASSWORD_2
        monev_bot.KEMNAKER_USERNAME_2 = None
        monev_bot.KEMNAKER_PASSWORD_2 = None
        try:
            self.assertEqual(monev_bot.sync_secondary_account(), "")
            self.assertFalse(monev_bot.is_secondary_pending("2026-11-23"))

            # Dengan KEMNAKER_USERNAME_2 aktif (mocked)
            os.environ["KEMNAKER_USERNAME_2"] = "user2@example.com"
            os.environ["KEMNAKER_PASSWORD_2"] = "secret2"
            with patch("monev_bot.login_kemnaker", return_value="tok2"), \
                 patch("monev_bot.api_call", return_value={"data": {"name": "Budi"}}), \
                 patch("monev_bot.periksa_absen_hari_ini", return_value=(False, None)), \
                 patch("monev_bot.submit_monev", return_value={"message": "ok"}) as mock_sub:
                note = monev_bot.sync_secondary_account(today_str="2026-11-23", template={"activity": "A", "learning": "L", "obstacles": "O"})
                self.assertIn("Akun 2 (Budi)", note)
                self.assertIn("Berhasil ikut diisi", note)
                mock_sub.assert_called_once()
                _, kwargs = mock_sub.call_args
                self.assertFalse(kwargs.get("mark_used"))

            # Jika akun ke-2 error, tidak melempar exception
            with patch("monev_bot.login_kemnaker", side_effect=Exception("Auth failed")):
                note_err = monev_bot.sync_secondary_account(today_str="2026-11-23")
                self.assertIn("Akun 2", note_err)
                self.assertIn("Gagal", note_err)

            # Uji is_secondary_pending & main(force=True) tidak double-submit Akun 1
            with patch("monev_bot.login_kemnaker", return_value="tok"), \
                 patch("monev_bot.periksa_absen_hari_ini", return_value=(False, None)):
                self.assertTrue(monev_bot.is_secondary_pending("2026-11-23"))

            with patch("monev_bot.login_kemnaker", return_value="tok1"), \
                 patch("monev_bot.periksa_absen_hari_ini", return_value=(True, {"date": "2026-11-23"})), \
                 patch("monev_bot.api_call", return_value={"data": [{"activity_log": "Kerja tim"}]}), \
                 patch("monev_bot.submit_monev") as mock_primary_sub, \
                 patch("monev_bot.sync_secondary_account", return_value="\n\n👥 *Akun 2 (Budi):* ✅ Berhasil ikut diisi") as mock_sync2:
                res = monev_bot.main(force=True, notify_telegram=False)
                self.assertEqual(res["status"], "already_submitted")
                mock_primary_sub.assert_not_called()
                mock_sync2.assert_called_once()
        finally:
            monev_bot.KEMNAKER_USERNAME_2 = old_mod_u2
            monev_bot.KEMNAKER_PASSWORD_2 = old_mod_p2
            if old_u2 is not None:
                os.environ["KEMNAKER_USERNAME_2"] = old_u2
            else:
                os.environ.pop("KEMNAKER_USERNAME_2", None)
            if old_p2 is not None:
                os.environ["KEMNAKER_PASSWORD_2"] = old_p2
            else:
                os.environ.pop("KEMNAKER_PASSWORD_2", None)

    def test_holiday_helper_and_skip_behavior(self):
        """Uji cek_hari_libur() dan perilaku skip Akun 1 & 2 pada libur nasional/cuti bersama"""
        from unittest.mock import patch

        # Hari kerja normal
        workday = datetime(2026, 12, 23, 9, 0, 0, tzinfo=monev_bot.WIB)
        self.assertFalse(monev_bot.cek_hari_libur(workday)["is_holiday"])

        # Akhir pekan
        saturday = datetime(2026, 12, 26, 9, 0, 0, tzinfo=monev_bot.WIB)
        res_wk = monev_bot.cek_hari_libur(saturday)
        self.assertTrue(res_wk["is_holiday"])
        self.assertEqual(res_wk["type"], "weekend")

        # Daftar tanggal libur nasional / cuti bersama di holidays.json
        expected_holidays = {
            "2026-12-24": "Cuti Bersama Hari Raya Natal",
            "2026-12-25": "Hari Raya Natal",
            "2027-01-01": "Tahun Baru 2027 Masehi",
            "2027-01-05": "Isra Mikraj Nabi Muhammad SAW 1448 H",
            "2027-02-05": "Cuti Bersama Tahun Baru Imlek 2578 Kongzili",
        }
        for ds, reason in expected_holidays.items():
            dt = datetime.strptime(ds + " 09:00:00", "%Y-%m-%d %H:%M:%S").replace(tzinfo=monev_bot.WIB)
            info = monev_bot.cek_hari_libur(dt)
            self.assertTrue(info["is_holiday"], ds)
            self.assertEqual(info["type"], "holiday", ds)
            self.assertEqual(info["reason"], reason, ds)

        # Pagi hari libur: kirim tepat 1 info Telegram tanpa login Kemnaker / sync Akun 2
        natal_pagi = datetime(2026, 12, 25, 9, 0, 0, tzinfo=monev_bot.WIB)
        with patch("monev_bot.datetime") as mock_dt, \
             patch("monev_bot.kirim_telegram") as mock_tg, \
             patch("monev_bot.login_kemnaker") as mock_login, \
             patch("monev_bot.sync_secondary_account") as mock_sync2:
            mock_dt.now.return_value = natal_pagi
            mock_dt.side_effect = lambda *args, **kw: datetime(*args, **kw)

            res_pagi = monev_bot.kirim_status_harian(waktu_label="pagi")
            self.assertEqual(res_pagi["status"], "holiday_skipped")
            self.assertTrue(res_pagi["notified"])
            mock_tg.assert_called_once()
            sent_text = mock_tg.call_args[0][0]
            self.assertIn("Hari Raya Natal", sent_text)
            self.assertIn("Akun 1 & Akun 2", sent_text)
            mock_login.assert_not_called()
            mock_sync2.assert_not_called()

        # Jam 15/18/21 & reminder pada hari libur: diam total
        natal_sore = datetime(2026, 12, 25, 15, 0, 0, tzinfo=monev_bot.WIB)
        with patch("monev_bot.datetime") as mock_dt, \
             patch("monev_bot.kirim_telegram") as mock_tg, \
             patch("monev_bot.login_kemnaker") as mock_login, \
             patch("monev_bot.sync_secondary_account") as mock_sync2:
            mock_dt.now.return_value = natal_sore
            mock_dt.side_effect = lambda *args, **kw: datetime(*args, **kw)

            res_main = monev_bot.main(force=False, notify_telegram=True)
            res_sore = monev_bot.kirim_status_harian(waktu_label="sore")
            res_malam = monev_bot.kirim_status_harian(waktu_label="malam")
            res_rem = monev_bot.kirim_pengingat_monev()

            for r in (res_main, res_sore, res_malam, res_rem):
                self.assertEqual(r["status"], "holiday_skipped")
            self.assertFalse(res_sore["notified"])
            self.assertFalse(res_malam["notified"])
            mock_tg.assert_not_called()
            mock_login.assert_not_called()
            mock_sync2.assert_not_called()

if __name__ == "__main__":
    unittest.main()
