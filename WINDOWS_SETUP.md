# Windows Setup Guide - Python 3.12

Panduan lengkap untuk setup Bladder ML di Windows dengan Python 3.12.

---

## Step 1: Install Python 3.12

1. Download Python 3.12 dari [python.org](https://www.python.org/downloads/)
2. Jalankan installer
3. **PENTING:** Centang "Add Python to PATH"
4. Click "Install Now"

### Verify Installation

Buka **Command Prompt** atau **PowerShell**:

```bash
python --version
```

Should show: `Python 3.12.x`

---

## Step 2: Navigate to Project Folder

```bash
cd C:\path\to\machine-learning
```

Atau gunakan File Explorer, klik kanan di folder project, pilih "Open in Terminal"

---

## Step 3: Create Virtual Environment (Recommended)

```bash
python -m venv venv
```

Ini akan membuat folder `venv` di project Anda.

---

## Step 4: Activate Virtual Environment

```bash
venv\Scripts\activate
```

Anda akan melihat `(venv)` di awal command prompt:
```
(venv) C:\path\to\machine-learning>
```

---

## Step 5: Install Dependencies

```bash
pip install -r requirements.txt
```

**Proses ini akan:**
- Download semua packages yang diperlukan
- Install pandas, numpy, xgboost, scikit-learn, dll
- Memakan waktu 2-5 menit tergantung koneksi internet

---

## Step 6: Verify Installation

```bash
python test_imports.py
```

**Expected output:**
```
Testing imports...

✓ Standard libraries
✓ pandas 2.x.x
✓ numpy 1.x.x
✓ xgboost 2.x.x
✓ scikit-learn 1.x.x
✓ joblib 1.x.x
✓ data_preprocessing
✓ feature_engineering
✓ model_training
✓ constraint_optimizer
✓ order_recommender
✓ Bladder Machine Learning - Complete.csv found

Import test completed!
```

---

## Step 7: Run Application

```bash
python main.py
```

---

## Daily Usage

### Setiap kali ingin bekerja:

1. **Open Terminal** di folder project
2. **Activate virtual environment:**
   ```bash
   venv\Scripts\activate
   ```
3. **Run aplikasi:**
   ```bash
   python main.py
   ```

### Setelah selesai:

```bash
deactivate
```

---

## Common Issues & Solutions

### Issue 1: "python is not recognized"

**Problem:**
```
'python' is not recognized as an internal or external command
```

**Solution:**
1. Reinstall Python 3.12
2. Pastikan centang "Add Python to PATH"
3. Restart Command Prompt
4. Atau gunakan full path: `C:\Python312\python.exe`

---

### Issue 2: "pip is not recognized"

**Problem:**
```
'pip' is not recognized as an internal or external command
```

**Solution:**
```bash
python -m pip install -r requirements.txt
```

---

### Issue 3: Permission Error

**Problem:**
```
PermissionError: [WinError 5] Access is denied
```

**Solution:**
1. Run Command Prompt as Administrator
2. Atau gunakan virtual environment (recommended)

---

### Issue 4: SSL Certificate Error

**Problem:**
```
SSL: CERTIFICATE_VERIFY_FAILED
```

**Solution:**
```bash
pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements.txt
```

---

### Issue 5: Long Path Error

**Problem:**
```
FileNotFoundError: [WinError 206] The filename or extension is too long
```

**Solution:**
1. Move project to shorter path (e.g., `C:\ML\`)
2. Or enable long paths in Windows:
   - Run as Admin: `reg add HKLM\SYSTEM\CurrentControlSet\Control\FileSystem /v LongPathsEnabled /t REG_DWORD /d 1`

---

## File Structure

```
C:\your-path\machine-learning\
├── venv\                    # Virtual environment (created)
├── src\
│   ├── data_preprocessing.py
│   ├── feature_engineering.py
│   ├── model_training.py
│   ├── constraint_optimizer.py
│   └── order_recommender.py
├── test\
│   ├── backtest_september.py
│   ├── compare_orders_september.py
│   └── run_all_tests.py
├── models\
│   └── trained_models\
├── main.py
├── requirements.txt
├── Bladder Machine Learning - Complete.csv
└── README.md
```

---

## Running Tests

### Backtest September:
```bash
python test\backtest_september.py
```

### Order Comparison:
```bash
python test\compare_orders_september.py
```

### All Tests:
```bash
python test\run_all_tests.py
```

---

## Tips for Windows Users

### 1. Use PowerShell or Command Prompt
- Avoid Git Bash for Python (may have path issues)
- PowerShell is recommended

### 2. Path Separators
- Windows uses backslash: `\`
- Example: `test\backtest_september.py`

### 3. Virtual Environment
- Always use virtual environment
- Prevents conflicts with other Python projects
- Easy to delete and recreate

### 4. Antivirus
- Some antivirus may block pip install
- Add Python folder to exclusions if needed

### 5. Editor
- Use VS Code, PyCharm, or Notepad++
- Avoid Notepad (encoding issues)

---

## Quick Reference

### Activate venv:
```bash
venv\Scripts\activate
```

### Deactivate venv:
```bash
deactivate
```

### Install packages:
```bash
pip install -r requirements.txt
```

### Run main app:
```bash
python main.py
```

### Run tests:
```bash
python test\run_all_tests.py
```

### Check Python version:
```bash
python --version
```

### Check installed packages:
```bash
pip list
```

---

## Troubleshooting Checklist

If something doesn't work:

- [ ] Python 3.12 installed?
- [ ] "Add to PATH" checked during install?
- [ ] Virtual environment activated? (see `(venv)` in prompt)
- [ ] Dependencies installed? (`pip list` shows packages)
- [ ] In correct folder? (`dir` shows main.py)
- [ ] Data file exists? (Bladder Machine Learning - Complete.csv)

---

## Getting Help

1. Check error message carefully
2. Google the error message
3. Check INSTALLATION.md for more details
4. Try reinstalling in virtual environment

---

## Example Session

```bash
# Open Command Prompt in project folder
C:\ML\machine-learning>

# Activate virtual environment
C:\ML\machine-learning> venv\Scripts\activate
(venv) C:\ML\machine-learning>

# Run application
(venv) C:\ML\machine-learning> python main.py

# Application starts...
============================================================
BLADDER MACHINE LEARNING - ORDER RECOMMENDATION SYSTEM
============================================================

1. Create Order
2. Model Performance
3. Retrain Model
4. Exit

Select option (1-4):
```

---

**Ready to use on Windows with Python 3.12!** 🎉
