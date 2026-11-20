# -*- coding: utf-8 -*-
"""P6 - kiem thu loi du bao bang du lieu GIA co dap an biet truoc (khong can mang, khong dung CSDL that).

1. Vung 70% / 90% phu dung ty le tren nen tong hop (GARCH-t biet truoc tham so) + do rong dung voi sigma that.
2. Cham diem forecasts: hit70 / hit90 / up_correct / pinball tinh tay; chua den han / thieu nen -> khong cham.
3. Khong nhin truoc: dac trung (ca chuoi phu funding/oi/dvol), du bao, xu huong 6 khung - doi du lieu SAU moc t
   khong lam doi ket qua tai t.
4. Canh bao pha vung / su kien / xu huong khong gui trung.
5. API trang (tom_tat, du_bao, nen, suc_khoe, do_trung, xu huong, van hanh) tren sqlite tao bang btcf.db.DB that,
   so khop voi btcf (score_summary, trend.current).

Can pandas/numpy/sklearn/arch -> chay bang .venv. Neu python hien tai thieu pandas (vd _python), file nay tu goi
lai chinh no bang LAVITA_COIN_PY hoac <goc>\\.venv\\Scripts\\python.exe; khong co ca hai -> bo qua (skip).
"""
import json, os, shutil, subprocess, sys, tempfile, time, unittest

GOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (GOC, os.path.join(GOC, 'giao_dien')):
    if p not in sys.path:
        sys.path.insert(0, p)

try:
    import numpy as np
    import pandas as pd
    import sklearn, arch, joblib, yaml   # noqa: F401
    CO_PANDAS = True
except ImportError:
    CO_PANDAS = False


def _py_venv():
    for p in (os.environ.get('LAVITA_COIN_PY'), os.path.join(GOC, '.venv', 'Scripts', 'python.exe'),
              os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(GOC))), '.venv', 'Scripts', 'python.exe')):  # worktree -> goc chinh
        if p and os.path.isfile(p):
            return p
    return None


if not CO_PANDAS:
    class LoiQuaVenv(unittest.TestCase):
        """Python nay thieu pandas -> chay lai file nay bang .venv, dat khi tat ca test ben trong dat."""
        def test_chay_bang_venv(self):
            py = _py_venv()
            if not py:
                self.skipTest('chua co .venv (hoac bien LAVITA_COIN_PY) - bo qua test loi du bao')
            r = subprocess.run([py, '-m', 'unittest', '-v', 'tests.test_p6_loi'], cwd=GOC, capture_output=True, timeout=1800,
                               stdin=subprocess.DEVNULL, env=dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONUTF8='1'))
            ra = r.stderr.decode('utf-8', 'replace')
            sys.stderr.write('\n   [.venv] ' + (ra.strip().splitlines() or ['?'])[-1] + ' - ' +
                             next((x for x in reversed(ra.splitlines()) if x.startswith('Ran ')), '') + '\n')
            self.assertEqual(r.returncode, 0, ra[-4000:])

else:
    from btcf import forecast as FC, models as M, notify as NT, trend as TR, xuhuong as XHC
    from btcf.config import Config
    from btcf.db import DB
    from btcf.features import build_features, feature_columns
    from btcf.selftest import _garch_path, _store

    H = 3_600_000

    def _cfg(g, **kw):
        c = Config(db_path=os.path.join(g, 'data', 'btc.sqlite'), model_dir=__import__('pathlib').Path(g, 'models'),
                   universe_size=0, watchlist=['BTCUSDT', 'ETHUSDT'], use_liq_map=False, rebound_alert=False)
        for k, v in kw.items():
            setattr(c, k, v)
        return c

    def _db_moi(g):
        os.makedirs(os.path.join(g, 'data'), exist_ok=True)
        return DB(os.path.join(g, 'data', 'btc.sqlite'))

    def _nen_gia(db, sym, gio, seed, p0=20000.0, end=None, w=2e-7, a=0.06, b=0.92):
        """Nen 1h GARCH(1,1)-t (tham so biet truoc), het tai 'end' (mac dinh: gio vua dong)."""
        rng = np.random.default_rng(seed)
        end = end or (pd.Timestamp.now(tz='UTC').floor('h') - pd.Timedelta(hours=1))
        idx = pd.date_range(end=end, periods=gio, freq='h', tz='UTC').as_unit('ns')
        sig, e = _garch_path(rng, gio, w=w, a=a, b=b)
        r = sig * e
        _store(db, sym, idx, r, p0, rng)
        return idx, r, sig

    def _bang(a, b):
        """2 bang dac trung bang nhau (NaN == NaN)."""
        a, b = a.astype(float), b.astype(float)
        return bool(((a == b) | (a.isna() & b.isna()) | np.isclose(a, b, rtol=1e-9, atol=1e-12)).all().all())

    # ------------------------------------------------------------------ 1. vung 70/90%
    class VungPhuDung(unittest.TestCase):
        """Du lieu GARCH-t: mo hinh huan luyen tren phan dau, kiem tren 2.500 gio CHUA THAY -> phu ~70% / ~90%."""

        @classmethod
        def setUpClass(cls):
            cls.g = tempfile.mkdtemp(prefix='p6_vung_')
            cls.cfg = _cfg(cls.g)
            db = _db_moi(cls.g)
            cls.N_TEST = 2500
            _nen_gia(db, 'BTCUSDT', 24 * 400 + cls.N_TEST, seed=11)
            cls.feat = build_features(db, 'BTCUSDT')
            cls.gb = dict(M.GB_PARAMS)
            M.GB_PARAMS.update(max_iter=60)                      # nhanh hon; do phu do hieu chinh conformal quyet dinh
            cls.mo = {hz: M.train_horizon(cls.feat.iloc[:-cls.N_TEST], hz, cls.cfg) for hz in ('1h', '4h')}

        @classmethod
        def tearDownClass(cls):
            M.GB_PARAMS.clear(); M.GB_PARAMS.update(cls.gb)
            shutil.rmtree(cls.g, ignore_errors=True)

        def _phu(self, hz):
            m, f = self.mo[hz], self.feat
            nv = M.garch_next_var(f['r1'], m.garch)
            sig = M.base_sigma(f, M.garch_h_var(nv, m.garch, m.h), m.h, self.cfg)
            z = (np.log(f['close'].shift(-m.h) / f['close']) / sig)
            test = f.index[-self.N_TEST:-m.h]
            zq = m.z_quantiles(f.loc[test].reindex(columns=m.features))
            zz = z.loc[test].values
            return np.mean((zz >= zq[:, 1]) & (zz <= zq[:, 3])), np.mean((zz >= zq[:, 0]) & (zz <= zq[:, 4]))

        def test_phu_1h(self):
            c70, c90 = self._phu('1h')          # 2.500 lan doc lap: sai so chuan ~0,9% / 0,6%
            self.assertTrue(0.64 <= c70 <= 0.76, c70)
            self.assertTrue(0.86 <= c90 <= 0.94, c90)

        def test_phu_4h(self):
            c70, c90 = self._phu('4h')          # cua so chong nhau -> ~600 lan doc lap, sai so rong hon
            self.assertTrue(0.60 <= c70 <= 0.80, c70)
            self.assertTrue(0.83 <= c90 <= 0.96, c90)

        def test_garch_hoc_dung_tham_so(self):
            g = self.mo['1h'].garch                      # du lieu that: alpha 0,06 beta 0,92 (alpha+beta 0,98)
            self.assertAlmostEqual(g['alpha'] + g['beta'], 0.98, delta=0.035)
            self.assertTrue(0.02 < g['alpha'] < 0.12, g)

        def test_du_bao_tang_dan_va_dung_moc(self):
            g = tempfile.mkdtemp(prefix='p6_fc_')
            try:
                cfg = _cfg(g)
                db = _db_moi(g)
                for hz, m in self.mo.items():
                    os.makedirs(cfg.model_dir / 'BTCUSDT', exist_ok=True)
                    joblib.dump(m, cfg.model_dir / 'BTCUSDT' / ('model_%s.joblib' % hz))
                rows = FC.run_forecast(cfg, db, 'BTCUSDT', self.feat)
                self.assertEqual(sorted(r['horizon'] for r in rows), ['1h', '4h'])
                t = int(self.feat.index[-1].value // 1_000_000)
                for r in rows:
                    self.assertTrue(r['q05'] <= r['q15'] <= r['q50'] <= r['q85'] <= r['q95'], r)
                    self.assertEqual(r['created_ts'], t)                                   # moc = gio dong nen cuoi
                    self.assertEqual(r['target_ts'], t + {'1h': 1, '4h': 4}[r['horizon']] * H)
                    self.assertEqual(r['price_now'], float(self.feat['close'].iloc[-1]))
                    self.assertTrue(0 < r['p_up'] < 1)
                r1, r4 = sorted(rows, key=lambda r: r['horizon'])
                self.assertGreater(r4['q95'] - r4['q05'], r1['q95'] - r1['q05'])           # tam xa hon -> vung rong hon
                self.assertEqual(len(db.load_forecasts()), 2)
            finally:
                shutil.rmtree(g, ignore_errors=True)

    class VungDungSigmaThat(unittest.TestCase):
        """Bien dong KHONG doi, phan phoi chuan sigma biet truoc -> vung 70% ~ +-1,036 sigma, 90% ~ +-1,645 sigma (mo hinh nen)."""

        def test_do_rong(self):
            g = tempfile.mkdtemp(prefix='p6_sig_')
            try:
                cfg = _cfg(g)
                db = _db_moi(g)
                rng = np.random.default_rng(5)
                n, s = 24 * 300, 0.004
                idx = pd.date_range(end=pd.Timestamp.now(tz='UTC').floor('h') - pd.Timedelta(hours=1), periods=n, freq='h', tz='UTC')
                _store(db, 'BTCUSDT', idx, rng.normal(0, s, n), 100.0, rng)
                feat = build_features(db, 'BTCUSDT')
                gb = dict(M.GB_PARAMS)
                M.GB_PARAMS.update(max_iter=30)
                try:
                    m = M.train_horizon(feat, '1h', cfg)
                finally:
                    M.GB_PARAMS.clear(); M.GB_PARAMS.update(gb)
                nv = M.garch_next_var(feat['r1'], m.garch)
                sig = float(M.base_sigma(feat.iloc[[-1]], M.garch_h_var(nv.iloc[[-1]], m.garch, 1), 1, cfg).iloc[0])
                self.assertAlmostEqual(sig, s, delta=s * 0.1)                              # sigma GARCH ~ sigma that
                m.use_ml_bands = False                                                     # do rieng vung mo hinh nen
                zq = m.z_quantiles(feat.iloc[[-1]].reindex(columns=m.features))[0]
                self.assertAlmostEqual((zq[3] - zq[1]) / 2 * sig / s, 1.036, delta=0.12)
                self.assertAlmostEqual((zq[4] - zq[0]) / 2 * sig / s, 1.645, delta=0.18)
            finally:
                shutil.rmtree(g, ignore_errors=True)

    # ------------------------------------------------------------------ 2. cham diem
    class ChamDiem(unittest.TestCase):
        def setUp(self):
            self.g = tempfile.mkdtemp(prefix='p6_cham_')
            self.db = _db_moi(self.g)
            self.t0 = 1_795_000_000_000 // H * H
            kl = pd.DataFrame({'open_time': [self.t0 + i * H for i in range(30)], 'open': 100.0, 'high': 101.0, 'low': 99.0,
                               'close': [100.0 + i for i in range(30)], 'volume': 1.0, 'quote_volume': 100.0, 'taker_buy_base': 0.5})
            self.db.upsert_klines('BTCUSDT', '1h', kl)           # nen mo luc t0+i*H dong gia 100+i luc t0+(i+1)*H

        def tearDown(self):
            shutil.rmtree(self.g, ignore_errors=True)

        def _fc(self, created, hz, target, q, p_up=0.6, price=100.0, sym='BTCUSDT'):
            self.db.save_forecast(dict(symbol=sym, created_ts=created, horizon=hz, target_ts=target, price_now=price,
                                       q05=q[0], q15=q[1], q50=q[2], q85=q[3], q95=q[4], p_up=p_up, sigma_base=0.01, model='ml'))

        def test_cham_dung_dap_an(self):
            t0 = self.t0
            Q = (90.0, 95.0, 100.0, 105.0, 110.0)
            self._fc(t0, '1h', t0 + 5 * H, Q)            # gia tai han = 104 -> trong 70%, trong 90%, tang dung (p_up 0,6)
            self._fc(t0 + H, '4h', t0 + 9 * H, Q, 0.4)   # 108 -> ngoai 70%, trong 90%, sai huong (du giam)
            self._fc(t0 + 2 * H, '1d', t0 + 20 * H, Q)   # 119 -> ngoai ca 2
            self._fc(t0 + 3 * H, '1w', t0 + 99 * H, Q)   # chua co nen -> chua cham
            self._fc(t0, '1h', t0 + 5 * H, Q, sym='ETHUSDT')   # coin khong co nen -> chua cham
            self.assertEqual(FC.score_forecasts(self.db), 3)
            d = self.db.load_forecasts().set_index(['symbol', 'horizon'])
            exp = {'1h': (104.0, 1, 1, 1), '4h': (108.0, 0, 1, 0), '1d': (119.0, 0, 0, 1)}
            for hz, (y, h70, h90, up) in exp.items():
                r = d.loc[('BTCUSDT', hz)]
                self.assertEqual((r.actual, r.hit70, r.hit90, r.up_correct), (y, h70, h90, up), hz)
                pin = np.mean([max(q * (y - v), (q - 1) * (y - v)) for q, v in zip((0.05, 0.15, 0.5, 0.85, 0.95), Q)]) / 100
                self.assertAlmostEqual(r.pinball, pin)
                self.assertIsNotNone(r.scored_ts)
            self.assertTrue(np.isnan(d.loc[('BTCUSDT', '1w')].actual))
            self.assertEqual(FC.score_forecasts(self.db), 0)          # khong cham lai
            sm = FC.score_summary(self.db)
            self.assertEqual(sm['1h'], dict(n=1, hit70=1.0, hit90=1.0, dir_acc=1.0, brier=(0.6 - 1) ** 2))
            self.assertAlmostEqual(sm['4h']['brier'], (0.4 - 1) ** 2)       # du giam 60% nhung gia tang
            self.assertNotIn('1w', sm)

        def test_bien_vung_tinh_la_trung(self):
            t0 = self.t0
            self._fc(t0, '1h', t0 + 5 * H, (90.0, 104.0, 104.0, 104.0, 104.0))   # gia dung bang bien -> van tinh trung
            FC.score_forecasts(self.db)
            r = self.db.load_forecasts().iloc[0]
            self.assertEqual((r.hit70, r.hit90), (1, 1))

    # ------------------------------------------------------------------ 3. khong nhin truoc
    class KhongNhinTruoc(unittest.TestCase):
        """2 CSDL giong het den moc t; CSDL B bi doi toan bo nen + chuoi phu SAU t. Moi thu tinh tai <= t phai trung."""

        @classmethod
        def setUpClass(cls):
            cls.g = tempfile.mkdtemp(prefix='p6_nhin_')
            cls.dbs = {}
            gio = 24 * 200
            het = pd.Timestamp.now(tz='UTC').floor('h') - pd.Timedelta(hours=1)
            for ten in ('A', 'B'):
                os.makedirs(os.path.join(cls.g, ten, 'data'))
                db = DB(os.path.join(cls.g, ten, 'data', 'btc.sqlite'))
                idx, r, sig = _nen_gia(db, 'BTCUSDT', gio, seed=3, end=het)
                _nen_gia(db, 'ETHUSDT', gio, seed=4, p0=1500.0, end=het)
                close_ms = idx.asi8 // 1_000_000 + H
                rng = np.random.default_rng(9)
                db.upsert_series('BTCUSDT:funding', list(zip(close_ms[::8], rng.normal(0, 1e-4, len(close_ms[::8])))))
                db.upsert_series('BTCUSDT:oi', list(zip(close_ms, 8e4 + np.cumsum(rng.normal(0, 50, gio)))))
                db.upsert_series('BTCUSDT:dvol', list(zip(close_ms, 50 + rng.normal(0, 2, gio))))
                db.upsert_series('BTCUSDT:etf_flow', list(zip(close_ms[::24], rng.normal(0, 300, len(close_ms[::24])))))
                cls.dbs[ten] = db
            cls.cat = gio - 300                                   # moc t = gio dong nen thu cat-1
            cls.t_ms = int(idx[cls.cat - 1].value // 1_000_000) + H
            db = cls.dbs['B']
            with db.conn() as c:                                  # doi tuong lai: gia x3, chuoi phu x-5
                c.execute('UPDATE klines SET close=close*3, high=high*3, low=low*0.5, volume=volume*7 WHERE open_time>=?', (cls.t_ms,))
                c.execute('UPDATE series SET value=value*-5 WHERE ts>?', (cls.t_ms,))
            cls.f = {}
            for ten, db in cls.dbs.items():
                btc = build_features(db, 'BTCUSDT')
                cls.f[ten] = (btc, build_features(db, 'ETHUSDT', market=btc))

        @classmethod
        def tearDownClass(cls):
            shutil.rmtree(cls.g, ignore_errors=True)

        def test_moc_dac_trung_la_gio_dong_nen(self):
            kl = self.dbs['A'].load_klines('BTCUSDT')
            self.assertTrue((self.f['A'][0].index == kl.index + pd.Timedelta(hours=1)).all())

        def test_dac_trung(self):
            t = pd.Timestamp(self.t_ms, unit='ms', tz='UTC')
            for i, ten in ((0, 'BTC'), (1, 'ETH')):
                a, b = self.f['A'][i].loc[:t], self.f['B'][i].loc[:t]
                self.assertEqual(len(a), self.cat)
                self.assertTrue(_bang(a, b), '%s: dac trung tai <= t doi khi doi du lieu sau t' % ten)
                sau_a, sau_b = self.f['A'][i].iloc[self.cat + 1:], self.f['B'][i].iloc[self.cat + 1:]
                self.assertFalse(_bang(sau_a[['ret_4']], sau_b[['ret_4']]))          # doi chung: sau t thi phai khac
            self.assertTrue(_bang(self.f['A'][0].loc[:t, ['funding', 'oi_chg_24h', 'dvol', 'etf_flow_1d']],
                                  self.f['B'][0].loc[:t, ['funding', 'oi_chg_24h', 'dvol', 'etf_flow_1d']]))

        def test_cat_du_lieu_bang_du_lieu_day_du(self):
            kl = self.dbs['A'].load_klines('BTCUSDT')
            cat = build_features(self.dbs['A'], 'BTCUSDT', kl=kl.iloc[:self.cat])
            self.assertTrue(_bang(cat, self.f['A'][0].iloc[:self.cat]))

        def test_du_bao(self):
            gb = dict(M.GB_PARAMS)
            M.GB_PARAMS.update(max_iter=20)
            cfg = _cfg(os.path.join(self.g, 'A'))
            try:
                m = M.train_horizon(self.f['A'][0].iloc[:self.cat], '1h', cfg)
            finally:
                M.GB_PARAMS.clear(); M.GB_PARAMS.update(gb)
            os.makedirs(cfg.model_dir / 'BTCUSDT', exist_ok=True)
            joblib.dump(m, cfg.model_dir / 'BTCUSDT' / 'model_1h.joblib')
            out = []
            for ten in ('A', 'B'):
                out.append(FC.run_forecast(cfg, self.dbs[ten], 'BTCUSDT', self.f[ten][0].iloc[:self.cat])[0])
            self.assertEqual(out[0], out[1])
            self.assertEqual(out[0]['created_ts'], self.t_ms)
            # cua so huan luyen: nhan (gia tuong lai) cua tap train ket thuc truoc giai doan hieu chinh
            ca_tu = pd.Timestamp(m.metrics['cal_from'])
            self.assertLess(m.metrics['rows_train'], self.f['A'][0].index.get_loc(ca_tu))

        def test_xu_huong_6_khung(self):
            kl_a, kl_b = self.dbs['A'].load_klines('BTCUSDT'), self.dbs['B'].load_klines('BTCUSDT')
            t = pd.Timestamp(self.t_ms, unit='ms', tz='UTC')
            n = 0
            for tf in TR.FRAMES:
                a, b = TR.analyze(kl_a, tf), TR.analyze(kl_b, tf)
                if a.empty:
                    continue
                n += 1
                a, b = a.loc[:t], b.loc[:t]
                self.assertTrue(len(a) and (a.index <= t).all())
                cot = ['close', 'ma', 's_struct', 's_ma', 's_mom', 'state', 'break', 'swing_hi', 'swing_lo']
                self.assertTrue(_bang(a[cot], b[cot]), 'xu huong %s nhin truoc' % tf.key)
                c = TR.analyze(kl_a.loc[:t - pd.Timedelta(hours=1)], tf)          # chi du lieu den t
                self.assertTrue(_bang(c[cot], a[cot].loc[c.index]), 'xu huong %s (cat) khac' % tf.key)
            self.assertGreaterEqual(n, 4)                        # 200 ngay: du MA cho 1h/4h/8h/1d

    # ------------------------------------------------------------------ 4. canh bao chong lap
    class CanhBaoKhongTrung(unittest.TestCase):
        def setUp(self):
            self.g = tempfile.mkdtemp(prefix='p6_cb_')
            self.cfg = _cfg(self.g, event_reminder_hours=[24, 1])
            self.db = _db_moi(self.g)
            self.tin = []
            self.cu = (NT.send_telegram, NT.events.upcoming)
            NT.send_telegram = lambda cfg, t: self.tin.append(t) or True
            NT.events.upcoming = lambda now, h: []
            now = int(time.time() * 1000) // H * H
            for sym, hz, han in (('BTCUSDT', '1h', now + H), ('BTCUSDT', '1d', now + 24 * H), ('BTCUSDT', '1w', now + 168 * H),
                                 ('ETHUSDT', '1h', now - H),               # het han -> khong canh bao
                                 ('SOLUSDT', '1h', now + H)):              # ngoai watchlist -> khong canh bao
                self.db.save_forecast(dict(symbol=sym, created_ts=now, horizon=hz, target_ts=han, price_now=100.0, q05=90.0,
                                           q15=95.0, q50=100.0, q85=105.0, q95=110.0, p_up=0.5, sigma_base=0.01, model='ml'))

        def tearDown(self):
            NT.send_telegram, NT.events.upcoming = self.cu
            shutil.rmtree(self.g, ignore_errors=True)

        def test_pha_vung(self):
            gia = {'BTCUSDT': 111.0, 'ETHUSDT': 500.0, 'SOLUSDT': 500.0}
            a = NT.check_alerts(self.cfg, self.db, gia)
            self.assertEqual(len(a), 2)                                  # BTC 1h + 1d (khung canh bao mac dinh), khong 1w/ETH/SOL
            self.assertTrue(all('BTC phá vùng 90%' in x for x in a))
            self.assertEqual(NT.check_alerts(self.cfg, self.db, gia), [])                 # lan 2: khong gui lai
            self.assertEqual(NT.check_alerts(self.cfg, self.db, {'BTCUSDT': 105.0}), [])  # trong vung 90%
            b = NT.check_alerts(self.cfg, self.db, {'BTCUSDT': 80.0})                      # thung xuong: su kien moi
            self.assertEqual(len(b), 2)
            self.assertTrue(all('thủng xuống' in x for x in b))
            self.assertEqual(NT.check_alerts(self.cfg, self.db, {'BTCUSDT': 80.0}), [])
            self.assertEqual(len(self.tin), 4)

        def test_vung_70(self):
            self.cfg.alert_band = '70'
            self.assertEqual(len(NT.check_alerts(self.cfg, self.db, {'BTCUSDT': 106.0})), 2)
            self.assertEqual(NT.check_alerts(self.cfg, self.db, {'BTCUSDT': 106.0}), [])

        def _dong_ho(self, now):
            import datetime as dt

            class DH(dt.datetime):
                @classmethod
                def now(cls, tz=None):
                    return now
            self.addCleanup(setattr, NT, 'datetime', NT.datetime)
            NT.datetime = DH

        def test_nhac_su_kien(self):
            """Binh thuong: nhac 1 lan khi con <= 24 gio, 1 lan khi con <= 1 gio; goi lai khong gui trung."""
            import datetime as dt
            t = dt.datetime(2030, 1, 2, 18, 0, tzinfo=dt.timezone.utc)
            NT.events.upcoming = lambda now, h: [('FOMC', t)]
            self._dong_ho(t - dt.timedelta(hours=23))
            a = NT.check_alerts(self.cfg, self.db, {})
            self.assertEqual(len(a), 1)
            self.assertIn('FOMC', a[0])
            self.assertEqual(NT.check_alerts(self.cfg, self.db, {}), [])
            self._dong_ho(t - dt.timedelta(minutes=30))
            self.assertEqual(len(NT.check_alerts(self.cfg, self.db, {})), 1)            # moc 1 gio
            self.assertEqual(NT.check_alerts(self.cfg, self.db, {}), [])

        def test_selftest_buoc6_qua_gio_tron(self):
            """Tai hien loi 'run.py selftest buoc 6 thinh thoang truot': du bao 1h tao luc gio tron T het han luc T+1h.
            Selftest chay qua T+1h (huan luyen 15-30 phut) -> chi con khung 1d; gia = q95(1h)*1,03 van trong vung 90% cua 1d."""
            import datetime as dt
            T = int(time.time() * 1000) // H * H
            for hz, han, w in (('1h', T + H, 0.01), ('1d', T + 24 * H, 0.05)):
                self.db.save_forecast(dict(symbol='ETHUSDT', created_ts=T + 1, horizon=hz, target_ts=han, price_now=100.0,
                                           q05=100 * (1 - w), q15=100.0, q50=100.0, q85=100.0, q95=100 * (1 + w), p_up=0.5,
                                           sigma_base=w, model='ml'))
            self._dong_ho(dt.datetime.fromtimestamp((T + H + 60_000) / 1000, dt.timezone.utc))     # 1 phut sau gio tron ke tiep
            cu = 100 * 1.01 * 1.03                                                     # cach tinh cu: q95 khung 1h
            self.assertEqual(NT.check_alerts(self.cfg, self.db, {'ETHUSDT': cu}), [])  # -> khong canh bao = selftest truot
            moi = 100 * 1.05 * 1.03                                                    # cach tinh moi: max q95 cac khung canh bao
            self.assertEqual(len(NT.check_alerts(self.cfg, self.db, {'ETHUSDT': moi})), 1)

        @unittest.expectedFailure
        def test_nhac_su_kien_lan_dau_khi_con_duoi_1_gio(self):
            """LOI DA BIET (P6): lan dau thay su kien khi con < 1 gio (may tat / vua them su kien) -> gui nhac moc 24 gio,
            5 phut sau gui THEM nhac moc 1 gio = 2 tin gan nhu trung. Sua (notify.check_alerts): duyet moc nho truoc
            hoac ghi khoa cho moi moc >= so gio con lai. Khi sua xong test nay se bao 'unexpected success' -> bo expectedFailure."""
            import datetime as dt
            t = dt.datetime(2030, 1, 2, 18, 0, tzinfo=dt.timezone.utc)
            NT.events.upcoming = lambda now, h: [('FOMC', t)]
            self._dong_ho(t - dt.timedelta(minutes=30))
            self.assertEqual(len(NT.check_alerts(self.cfg, self.db, {})), 1)
            self.assertEqual(NT.check_alerts(self.cfg, self.db, {}), [])

        def test_xu_huong(self):
            """Tim moc cat nen ma khung 1h vua doi trang thai / gay cau truc -> canh bao 1 lan, goi lai khong gui."""
            _nen_gia(self.db, 'BTCUSDT', 24 * 30, seed=21)
            kl = self.db.load_klines('BTCUSDT')
            self.cfg.trend_alert_tfs = ['1h']
            self.cfg.watchlist = ['BTCUSDT']
            goc = self.db.load_klines
            for cat in range(len(kl), len(kl) - 300, -1):
                v = TR.current(kl.iloc[:cat], [TR.TF_BY_KEY['1h']])['1h']
                if v['state'] != v['prev_state'] or v['break']:
                    break
            else:
                self.fail('khong tim duoc moc doi xu huong')
            self.db.load_klines = lambda s, i='1h': kl.iloc[:cat]
            try:
                a = NT.check_trend_alerts(self.cfg, self.db)
                self.assertTrue(a)
                self.assertTrue(all('BTC khung Giờ' in x for x in a))
                self.assertEqual(NT.check_trend_alerts(self.cfg, self.db), [])
            finally:
                self.db.load_klines = goc

    # ------------------------------------------------------------------ 5. API trang tren sqlite btcf that
    class ApiTrangTrenCsdlThat(unittest.TestCase):
        """CSDL tao bang btcf (schema that) + du bao luu bang save_forecast + cham bang score_forecasts;
        trang (chi doc sqlite, khong pandas) phai doc dung va khop so voi btcf."""

        @classmethod
        def setUpClass(cls):
            import trang_coin as C
            import xu_huong as XHG
            import van_hanh as VHG
            import lavita_van_hanh as VH
            import lavita_kiem_du_lieu as KD
            cls.C, cls.XHG, cls.VHG, cls.VH, cls.KD = C, XHG, VHG, VH, KD
            cls.g = tempfile.mkdtemp(prefix='p6_api_')
            for d in ('data', 'reports', 'models'):
                os.makedirs(os.path.join(cls.g, d))
            with open(os.path.join(cls.g, 'config.yaml'), 'w', encoding='utf-8') as f:
                f.write('watchlist: [BTCUSDT, ETHUSDT]\n')
            db = DB(os.path.join(cls.g, 'data', 'btc.sqlite'))
            cls.db = db
            cls.gio = 24 * 60
            _nen_gia(db, 'BTCUSDT', cls.gio, seed=31)
            _nen_gia(db, 'ETHUSDT', cls.gio, seed=32, p0=1500.0)
            # du bao gia: moi 6 gio, khung 1h/1d, vung +-1%/+-2%/+-3%/+-4% quanh gia luc du bao
            kl = {s: db.load_klines(s) for s in ('BTCUSDT', 'ETHUSDT')}
            for s, k in kl.items():
                dong = pd.Series(k['close'].values, index=k['open_time'].values + H)
                for t in dong.index[24 * 40::6]:
                    p = float(dong[t])
                    for hz, h, w in (('1h', 1, 0.004), ('1d', 24, 0.02)):
                        db.save_forecast(dict(symbol=s, created_ts=int(t), horizon=hz, target_ts=int(t + h * H), price_now=p,
                                              q05=p * (1 - 2 * w), q15=p * (1 - w), q50=p, q85=p * (1 + w), q95=p * (1 + 2 * w),
                                              p_up=0.55, sigma_base=w, model='ml+p' if hz == '1d' else 'base'))
            cls.n_cham = FC.score_forecasts(db)
            cls.cu = (C.GOC, VHG.GOC, VH.GOC, KD.GOC, C.BM._KHO)
            C.BM._KHO = type('KhoRong', (), dict(doc=lambda s, t: None, ghi=lambda s, *a: None, xoa=lambda s, t: False))()
            C.GOC = VHG.GOC = VH.GOC = KD.GOC = cls.g
            XHG.gan(goc=cls.g, watchlist=C._watchlist)
            XHC.chay_hien_tai(db, ['BTCUSDT', 'ETHUSDT'], out_dir=os.path.join(cls.g, 'reports'))

        @classmethod
        def tearDownClass(cls):
            cls.C.GOC, cls.VHG.GOC, cls.VH.GOC, cls.KD.GOC, cls.C.BM._KHO = cls.cu
            cls.XHG.gan(goc=GOC)
            shutil.rmtree(cls.g, ignore_errors=True)

        def test_tom_tat(self):
            t = self.C.tom_tat({})
            self.assertIsNotNone(t['db'])
            self.assertGreater(t['db']['mb'], 0)
            self.assertEqual(t['so_model'], 0)

        def test_du_bao(self):
            d = self.C.du_bao({})
            self.assertTrue(d['co'])
            self.assertEqual([w['symbol'] for w in d['watch']], ['BTCUSDT', 'ETHUSDT'])
            moi = self.db.latest_forecasts('BTCUSDT')
            btc = d['watch'][0]
            self.assertEqual(btc['gia'], float(moi.price_now.iloc[0]))
            self.assertEqual([k['hz'] for k in btc['khung']], ['1h', '1d'])

        def test_do_trung_khop_btcf(self):
            d = self.C.do_trung({})
            self.assertTrue(d['co'])
            sm = FC.score_summary(self.db, last_n=10 ** 9)
            for hz in ('1h', '1d'):
                self.assertEqual(d['tong'][hz]['n'], sm[hz]['n'])
                self.assertAlmostEqual(d['tong'][hz]['hit70'], sm[hz]['hit70'])
                self.assertAlmostEqual(d['tong'][hz]['hit90'], sm[hz]['hit90'])
            self.assertEqual(sum(d['tong'][h]['n'] for h in d['tong']), self.n_cham)
            self.assertEqual(sum(d['cho'].values()), len(self.db.load_forecasts(scored=False)))

        def test_suc_khoe(self):
            d = self.C.suc_khoe({})
            self.assertTrue(d['co'])
            self.assertEqual(set(d['o']['BTCUSDT']), {'1h', '1d'})
            for o in d['o']['BTCUSDT'].values():
                self.assertEqual(o['mau_kd'], 'xam')                   # chua kiem dinh lui
                self.assertIn(o['mau_tt'], ('xanh', 'vang', 'do'))

        def test_nen(self):
            k = self.db.load_klines('BTCUSDT')
            d1 = self.C.nen({'symbol': 'btcusdt', 'khung': '1h'})
            self.assertEqual(len(d1['nen']), 240)
            self.assertEqual(d1['nen'][-1][4], float(k['close'].iloc[-1]))
            d4 = self.C.nen({'symbol': 'BTCUSDT', 'khung': '4h'})
            r4 = k.resample('4h', origin='epoch', label='left', closed='left').agg({'high': 'max', 'low': 'min', 'close': 'last'})
            for t, o, h, l, c, v in d4['nen'][-10:]:
                x = r4.loc[pd.Timestamp(t, unit='ms', tz='UTC')]
                self.assertEqual((h, l, c), (x.high, x.low, x.close))
            self.assertEqual([x['horizon'] for x in d4['du_bao']], ['1h', '1d'])
            self.assertFalse(self.C.nen({'symbol': 'XRPUSDT'})['co'])
            with self.assertRaises(ValueError):
                self.C.nen({'symbol': "BTC'; --"})

        def test_xu_huong(self):
            d = self.XHG.xu_huong({'coin': 'BTCUSDT'})
            self.assertTrue(d['co'])
            self.assertEqual(d['ds_coin'], ['BTCUSDT', 'ETHUSDT'])
            ht = json.load(open(os.path.join(self.g, 'reports', 'xu_huong_hien_tai.json'), encoding='utf-8'))
            cur = TR.current(self.db.load_klines('BTCUSDT'), TR.FRAMES)
            self.assertEqual({k: v['state'] for k, v in ht['coin']['BTCUSDT'].items()}, {k: v['state'] for k, v in cur.items()})

        def test_van_hanh(self):
            kq = self.KD.kiem(os.path.join(self.g, 'data', 'btc.sqlite'))
            self.assertEqual(kq['muc'], 'ok', kq['tom_tat'])            # nen giả lien tuc den gio vua dong
            self.KD.luu(kq)
            self.VH.ghi('thu', viec='p6')
            d = self.VHG.van_hanh({})
            self.assertEqual(d['kiem']['muc'], 'ok')
            self.assertEqual(d['nhat_ky'][0]['loai'], 'thu')


if __name__ == '__main__':
    unittest.main()
