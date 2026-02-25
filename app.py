from flask import Flask, render_template, request, redirect, url_for, flash
from datetime import datetime, timedelta
import re

app = Flask(__name__)
app.secret_key = 'rahasia'

targets = []

def validate_nama(nama):
    if not nama:
        return False, "Nama target wajib diisi."
    if len(nama) > 50:
        return False, "Nama target maksimal 50 karakter."
    if not re.match(r'^[a-zA-Z0-9\s ]+$', nama):
        return False, "Nama target hanya boleh huruf, angka, dan spasi."
    return True, ""

def validate_nominal(nominal_str):
    try:
        nominal = int(nominal_str)
    except ValueError:
        return False, "Target nominal harus berupa angka."
    if nominal <100000:
        return False, "Target nominal minimal 100.000."
    if nominal >= 100000000:
        return False, "Target nominal maksimal 100.000.000."
    return True, nominal

def validate_tanggal(tanggal_str):
    try:
        tanggal = datetime.strptime(tanggal_str, '%Y-%m-%d').date()
    except ValueError:
        return False, "Format tanggal tidak valid."
    hari_ini = datetime.now().date()
    max_tanggal = hari_ini + timedelta(days=365)
    if tanggal < hari_ini:
        return False, "Tanggal mulai tidak boleh kurang dari hari ini."
    if tanggal > max_tanggal:
        return False, "Tanggal mulai tidak boleh lebih dari 1 tahun ke depan."
    return True, tanggal

def hitung_total(nominal, jangka_waktu, status, asuransi, kategori):
    setoran_bulanan_int = nominal
    setoran_bulanan_float = nominal / jangka_waktu

    diskon = 0
    biaya_asuransi = 0
    error_asuransi = False

    if asuransi and kategori == 'Dana Darurat':
        error_asuransi = True
    else:
        if status == 'Premium' and jangka_waktu == 12:
            diskon = 10000
        if asuransi:
            biaya_asuransi = int(nominal * 0.05)
    total = nominal + biaya_asuransi - diskon
    return {
        'setoran_bulanan_int': setoran_bulanan_int,
        'setoran_bulanan_float': setoran_bulanan_float,
        'diskon': diskon,
        'biaya_asuransi': biaya_asuransi,
        'total': total,
        'error_asuransi': error_asuransi
    }

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/create', methods=['POST'])
def create():
    nama = request.form['nama']
    nominal_str = request.form['nominal']
    tanggal_str = request.form['tanggal']
    jangka_waktu = int(request.form['jangka_waktu'])
    status = request.form['status']
    asuransi = 'asuransi' in request.form
    kategori = request.form['kategori']

    valid_nama, error_nama = validate_nama(nama)
    if not valid_nama:
        flash(error_nama, 'error')
        return redirect(url_for('index'))

    valid_nominal, nominal_or_error = validate_nominal(nominal_str)
    if not valid_nominal:
        flash(nominal_or_error, 'error')
        return redirect(url_for('index'))
    nominal = nominal_or_error

    if jangka_waktu not in [3, 6, 12]:
        flash("Jangka waktu tidak valid.", 'error')
        return redirect(url_for('index'))
    jangka_waktu = int(jangka_waktu)

    valid_tanggal, tanggal_or_error = validate_tanggal(tanggal_str)
    if not valid_tanggal:
        flash(tanggal_or_error, 'error')
        return redirect(url_for('index'))
    tanggal = tanggal_or_error

    hasil_hitung = hitung_total(nominal, jangka_waktu, status, asuransi, kategori)
    if hasil_hitung['error_asuransi']:
        flash("Asuransi tidak tersedia untuk kategori Dana Darurat.", 'error')
        return redirect(url_for('index'))

    target = {
        'nama': nama,
        'nominal': nominal,
        'tanggal': tanggal,
        'jangka_waktu': jangka_waktu,
        'status': status,
        'asuransi': asuransi,
        'kategori': kategori,
        'setoran_bulanan_int': hasil_hitung['setoran_bulanan_int'],
        'setoran_bulanan_float': hasil_hitung['setoran_bulanan_float'],
        'diskon': hasil_hitung['diskon'],
        'biaya_asuransi': hasil_hitung['biaya_asuransi'],
        'total': hasil_hitung['total']
    }
    targets.append(target)
    
    return render_template('result.html', target=target)

@app.route('/list')
def list_targets():
    return render_template('list.html', targets=targets)

if __name__ == '__main__':
    app.run(debug=True)rue)