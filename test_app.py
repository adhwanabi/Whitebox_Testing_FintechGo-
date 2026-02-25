import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

import app as app_module


class WhiteBoxAppTest(unittest.TestCase):
    def setUp(self):
        app_module.app.config['TESTING'] = True
        app_module.app.config['WTF_CSRF_ENABLED'] = False
        app_module.targets.clear()
        self.client = app_module.app.test_client()

    def _valid_form_data(self):
        return {
            'nama': 'TargetRumah',
            'nominal': '2500000',
            'tanggal': (datetime.now().date() + timedelta(days=2)).strftime('%Y-%m-%d'),
            'jangka_waktu': '6',
            'status': 'Regular',
            'kategori': 'Pendidikan',
            'asuransi': 'on',
        }

    def test_validate_nama_empty(self):
        valid, message = app_module.validate_nama('')
        self.assertFalse(valid)
        self.assertEqual(message, 'Nama target wajib diisi.')

    def test_validate_nama_too_long(self):
        valid, message = app_module.validate_nama('b' * 60)
        self.assertFalse(valid)
        self.assertEqual(message, 'Nama target maksimal 50 karakter.')

    def test_validate_nama_invalid_char(self):
        valid, message = app_module.validate_nama('Rumah#2026')
        self.assertFalse(valid)
        self.assertEqual(message, 'Nama target hanya boleh huruf, angka, dan spasi.')

    def test_validate_nama_valid(self):
        valid, message = app_module.validate_nama('Rumah 2026')
        self.assertTrue(valid)
        self.assertEqual(message, '')

    def test_validate_nominal_non_numeric(self):
        valid, message = app_module.validate_nominal('xyz')
        self.assertFalse(valid)
        self.assertEqual(message, 'Target nominal harus berupa angka.')

    def test_validate_nominal_too_small(self):
        valid, message = app_module.validate_nominal('90000')
        self.assertFalse(valid)
        self.assertEqual(message, 'Target nominal minimal 100.000.')

    def test_validate_nominal_too_large(self):
        valid, message = app_module.validate_nominal('200000000')
        self.assertFalse(valid)
        self.assertEqual(message, 'Target nominal maksimal 100.000.000.')

    def test_validate_nominal_valid(self):
        valid, nominal = app_module.validate_nominal('5000000')
        self.assertTrue(valid)
        self.assertEqual(nominal, 5000000)

    def test_validate_tanggal_invalid_format(self):
        valid, message = app_module.validate_tanggal('01-01-2026')
        self.assertFalse(valid)
        self.assertEqual(message, 'Format tanggal tidak valid.')

    def test_validate_tanggal_past_date(self):
        yesterday = (datetime.now().date() - timedelta(days=2)).strftime('%Y-%m-%d')
        valid, message = app_module.validate_tanggal(yesterday)
        self.assertFalse(valid)
        self.assertEqual(message, 'Tanggal mulai tidak boleh kurang dari hari ini.')

    def test_validate_tanggal_over_one_year(self):
        over_one_year = (datetime.now().date() + timedelta(days=400)).strftime('%Y-%m-%d')
        valid, message = app_module.validate_tanggal(over_one_year)
        self.assertFalse(valid)
        self.assertEqual(message, 'Tanggal mulai tidak boleh lebih dari 1 tahun ke depan.')

    def test_validate_tanggal_valid(self):
        today = datetime.now().date().strftime('%Y-%m-%d')
        valid, tanggal = app_module.validate_tanggal(today)
        self.assertTrue(valid)
        self.assertEqual(tanggal, datetime.now().date())

    def test_hitung_total_asuransi_dana_darurat_error(self):
        hasil = app_module.hitung_total(3000000, 6, 'Premium', True, 'Dana Darurat')
        self.assertTrue(hasil['error_asuransi'])
        self.assertEqual(hasil['diskon'], 0)
        self.assertEqual(hasil['biaya_asuransi'], 0)
        self.assertEqual(hasil['total'], 3000000)

    def test_hitung_total_premium_12_bulan_diskon(self):
        hasil = app_module.hitung_total(2400000, 12, 'Premium', False, 'Liburan')
        self.assertFalse(hasil['error_asuransi'])
        self.assertEqual(hasil['diskon'], 10000)
        self.assertEqual(hasil['biaya_asuransi'], 0)
        self.assertEqual(hasil['total'], 2390000)

    def test_hitung_total_asuransi_non_dana_darurat(self):
        hasil = app_module.hitung_total(1500000, 6, 'Regular', True, 'Rumah')
        self.assertFalse(hasil['error_asuransi'])
        self.assertEqual(hasil['diskon'], 0)
        self.assertEqual(hasil['biaya_asuransi'], 75000)
        self.assertEqual(hasil['total'], 1575000)

    @patch('app.render_template', return_value='INDEX_PAGE')
    def test_index_route(self, mocked_render):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_data(as_text=True), 'INDEX_PAGE')
        mocked_render.assert_called_once_with('index.html')

    def test_create_route_invalid_nama_redirects(self):
        data = self._valid_form_data()
        data['nama'] = ''
        response = self.client.post('/create', data=data, follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(app_module.targets), 0)

    def test_create_route_invalid_nominal_redirects(self):
        data = self._valid_form_data()
        data['nominal'] = 'zzz'
        response = self.client.post('/create', data=data, follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(app_module.targets), 0)

    def test_create_route_invalid_jangka_waktu_redirects(self):
        data = self._valid_form_data()
        data['jangka_waktu'] = '3'
        response = self.client.post('/create', data=data, follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(app_module.targets), 0)

    def test_create_route_invalid_tanggal_redirects(self):
        data = self._valid_form_data()
        data['tanggal'] = 'wrong-date'
        response = self.client.post('/create', data=data, follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(app_module.targets), 0)

    def test_create_route_asuransi_dana_darurat_redirects(self):
        data = self._valid_form_data()
        data['kategori'] = 'Dana Darurat'
        response = self.client.post('/create', data=data, follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(app_module.targets), 0)

    @patch('app.render_template', return_value='RESULT_PAGE')
    def test_create_route_success(self, mocked_render):
        data = self._valid_form_data()
        response = self.client.post('/create', data=data, follow_redirects=False)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_data(as_text=True), 'RESULT_PAGE')
        self.assertEqual(len(app_module.targets), 1)

        created_target = app_module.targets[0]
        self.assertEqual(created_target['nama'], 'TargetRumah')
        self.assertEqual(created_target['nominal'], 2500000)
        self.assertEqual(created_target['jangka_waktu'], 6)
        self.assertEqual(created_target['status'], 'Regular')
        self.assertTrue(created_target['asuransi'])
        self.assertEqual(created_target['kategori'], 'Pendidikan')

        mocked_render.assert_called_once()
        args, kwargs = mocked_render.call_args
        self.assertEqual(args[0], 'result.html')
        self.assertIn('target', kwargs)

    @patch('app.render_template', return_value='LIST_PAGE')
    def test_list_targets_route(self, mocked_render):
        app_module.targets.append({'nama': 'Sample'})
        response = self.client.get('/list')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_data(as_text=True), 'LIST_PAGE')
        mocked_render.assert_called_once_with('list.html', targets=app_module.targets)


if __name__ == '__main__':
    unittest.main()