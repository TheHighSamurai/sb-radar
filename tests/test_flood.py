"""Offline tests: page-scraped shops still work, and one run can never flood Discord."""
import importlib.util, os, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("tracker", os.path.join(ROOT, "tracker.py"))
t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)


class Page:
    status_code = 200
    text = "<h2>Nike SB Dunk Low Pro &quot;Muni Fast Pass&quot;</h2>"


class FloodTests(unittest.TestCase):
    def test_scraped_listing_reads_clean_and_keeps_its_cached_id(self):
        with mock.patch.object(t.requests, "get", lambda *a, **k: Page()):
            f = t.fetch_html({"name": "Jerics Skate", "url": "https://x.test"})[0]
        self.assertEqual(f["title"], 'Nike SB Dunk Low Pro "Muni Fast Pass"')
        self.assertEqual(f["id"], "Jerics Skate::html::nike sb dunk low pro &quot;muni fast pass&quot;")

    def test_discord_posts_are_capped_dunks_first_and_nothing_repeats(self):
        store = {"name": "S", "url": "https://s.test"}
        cache = {"seen": {"old"}, "shopify": {}, "seeded_stores": {"S"}, "weekly_digest": [], "apparel_seeded": True,
                 "nike_dunk_seeded": True, "boutique_reseed": True, "stock": {}, "oos": {}, "avail": {},
                 "muted": {}, "msgs": {}, "news": []}
        def finds(s, c):
            c.setdefault("_fetched", set()).add("S")
            mk = lambda i, d: {"id": f"S::{i}", "store": "S", "title": f"Shoe {i}", "price": "1", "sizes": "11",
                               "link": f"https://s.test/{i}", "image": None, "keys": [], "local": False,
                               "apparel": False, "feed": "dunks" if d else "sbs", "sb": True}
            return [f for f in [mk(i, i >= 490) for i in range(500)] if f["id"] not in c["seen"]]
        posts, mails = [], []
        with mock.patch.object(t, "STORES", [store]), mock.patch.object(t, "load_cache", lambda: cache), \
             mock.patch.object(t, "save_cache", lambda c: None), mock.patch.object(t, "check_store", finds), \
             mock.patch.object(t, "process_mutes", lambda c: None), mock.patch.object(t, "refresh_sizes", lambda f, c: f), \
             mock.patch.object(t, "maybe_send_weekly_digest", lambda c: None), \
             mock.patch.object(t, "send_discord", posts.append), \
             mock.patch.object(t, "send_email", lambda f, s=None: mails.append(len(f))):
            t.run()
            self.assertEqual(len(posts), t.MAX_DISCORD_PER_RUN)
            self.assertTrue(all(p["feed"] == "dunks" for p in posts[:10]))
            self.assertEqual(mails, [10])
            t.run()
            self.assertEqual(len(posts), t.MAX_DISCORD_PER_RUN)


if __name__ == "__main__":
    unittest.main()
