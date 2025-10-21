# Machine Learning

Project: Bladder Machine Learning

## Table of Contents

- [Introduction](#introduction)
- [Data](#data)
- [Model](#model)
- [Constraints](#constraints)
- [Evaluation](#evaluation)
- [Conclusion](#conclusion)

## Introduction

Project ini tentang bladder machine learning untuk memprediksi kebutuhan bladder dan plan order.

## Data

Data yang digunakan adalah data historis bladder dari tahun 2024 sampai 2025 bulan September.
Data ini berisi Scrap/Pemakaian (EA Bladder), Prod. Qty (EA Tire), Cycle (EA Bladder/EA Tire), Stock (EA Bladder), History Order (EA Bladder) by maker,
Kapasitas Box (EA Bladder) by maker, Main Maker, Onboarding Status, ETA Bladder.

Masing-masing data ini akan diolah dan dijadikan fitur untuk model machine learning. Data historis tersedia per bulan, tahun, dan spec bladder.

Contoh data:

| Month | Year | Spec   | Scrap | Prod Qty | Cycle | Stock | History Order by maker | Kapasitas Box by maker | Main Maker | Onboarding Stock | ETA Bladder |
| ----- | ---- | ------ | ----- | -------- | ----- | ----- | ---------------------- | ---------------------- | ---------- | ---------------- | ----------- |
| 1     | 2025 | BE46AI | 215   | 77032    | 358   | 579   | ---                    | ---                    | XS         | TRUE             | 10/18/2025  |
| 2     | 2025 | BE46AI | 215   | 77032    | 358   | 579   | ---                    | ---                    | XS         | TRUE             | 10/18/2025  |
| 3     | 2025 | BE46AI | 215   | 77032    | 358   | 579   | ---                    | ---                    | XS         | TRUE             | 10/18/2025  |
| 4     | 2025 | BE46AI | 215   | 77032    | 358   | 579   | ---                    | ---                    | XS         | TRUE             | 10/18/2025  |

ETA adalah tanggal yang diharapkan bladder akan sampai di gudang, tetapi jika is Onboarding Stock TRUE. Jika is Onboarding Stock FALSE maka tidak perlu dihitung.

## Model

Model yang digunakan adalah XGBoost untuk prediksi kebutuhan bladder dan menentukan plan order.
Prediksi akan dilakukan per spec bladder.
Jika ada model atau method lain yang lebih baik, boleh digunakan.

## Constraints

Constraints yang diterapkan adalah:

1. Minimum Order adalah 1 box, dan harus full box. TIDAK BOLEH 0.5 box.
2. Container:
   - DA: 20ft = 20 box, 40ft = 44 box
   - XS: 20ft = 28 box, 40ft = 56 box
   - HN: 20ft = 28 box, 40ft = 56 box
3. Kombinasi Order khusus DA dan XS boleh:
   - DA: 20ft = 20 box, atau 40ft = 44 box, atau 1x20ft + 1x40ft = 64 box
   - XS: 20ft = 28 box, atau 40ft = 56 box, atau 1x20ft + 1x40ft = 84 box
4. Order harus full kapasitas container, terkecuali HN.
5. Dalam satu container TIDAK BOLEH ada order dari maker yang berbeda.
6. Dalam satu container BOLEH diisi oleh lebih dari 1 spec bladder. (Misal BE46AI 13 Box dan BD40AI 8 Box)
7. Ketentuan Kapasitas strict dan harus diikuti, TIDAK BISA ORDER 1x20ft <20 box, atau 1x40ft <44 box. KECUALI HN.

Ketika menentukan order, minimum safety stock adalah 1.5 Bulan kedepan. Sejak order diterima, maka safety stock akan dihitung dari situ. Perhitungannya adalah $\frac{Stock}{Scrap}$ 3 Bulan terakhir atau $\frac{Stock}{Scrap}$ 6 Bulan terakhir, yang mana yang lebih akurat. Contoh BE46AI rata-rata Scrap adalah 215 EA per bulan, maka safety stock adalah $\frac{579}{215}$ = 2.6 Bulan.

Lead time order adalah 5-6 Minggu sejak order dibuat. Misal saya order di range tanggal 1-7 diawal bulan, maka lead time terhitung dari situ. Jadi kurang lebih sampai tanggal 15-21 di bulan berikutnya.

## Evaluation

Evaluation akan dilakukan dengan menggunakan metode Root Mean Square Error (RMSE) dan R-Squared.
Kalkulasikan error dan accuracy dari prediksi model.

## Conclusion

Bandingkan prediksi model dengan data historis untuk mengetahui akurasi model.

## Output

Output dari model akan berupa:

1. Prediksi kebutuhan bladder per spec bladder (dalam box dan EA).
2. Plan order per spec bladder (dalam satu box dan EA).
3. Buatkan menu CLI untuk pilihan app, contoh menu:
   - Create Order
   - Model Performance
   - Retrain Model
   - Exit
