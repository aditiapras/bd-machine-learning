# Installation Guide

## Recommended: Python 3.12

Python 3.12 is the **recommended version** for this project. It has full support for all dependencies and is production-ready.

---

## Installation Steps

### 1. Check Python Version

```bash
python --version
# or
python3 --version
# or
python3.12 --version
```

**Required:** Python 3.12 (recommended) or Python 3.10+

---

### 2. Install Dependencies

#### Option A: Direct Installation (Quick)

```bash
pip install -r requirements.txt
```

#### Option B: Virtual Environment (Recommended)

**macOS/Linux:**
```bash
# Create virtual environment
python3.12 -m venv venv

# Activate
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

**Windows:**
```bash
# Create virtual environment
python -m venv venv

# Activate
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

---

### 3. Verify Installation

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
✓ Custom modules
✓ data_preprocessing
✓ feature_engineering
✓ model_training
✓ constraint_optimizer
✓ order_recommender
✓ Data file found

Import test completed!
```

---

## Troubleshooting

### Issue 1: Python 3.14 Compatibility Issues

**Problem:**
```
BackendUnavailable: Cannot import 'setuptools.build_meta'
```

**Solution:**
Use Python 3.12 instead:
```bash
# Install Python 3.12
brew install python@3.12  # macOS
# or download from python.org

# Use Python 3.12
python3.12 -m pip install -r requirements.txt
```

---

### Issue 2: XGBoost OpenMP Error (macOS)

**Problem:**
```
XGBoostError: XGBoost Library (libxgboost.dylib) could not be loaded.
libomp.dylib not found
```

**Solution:**
```bash
# Install OpenMP
brew install libomp

# Then reinstall xgboost
pip install --force-reinstall xgboost
```

---

### Issue 3: Permission Denied (macOS/Linux)

**Problem:**
```
Permission denied when installing packages
```

**Solution:**
```bash
# Use --user flag
pip install --user -r requirements.txt

# Or use virtual environment (recommended)
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

---

### Issue 4: pip not found

**Problem:**
```
pip: command not found
```

**Solution:**
```bash
# Use python -m pip
python -m pip install -r requirements.txt

# Or install pip
python -m ensurepip --upgrade
```

---

### Issue 5: Module Not Found After Installation

**Problem:**
```
ModuleNotFoundError: No module named 'pandas'
```

**Solution:**
```bash
# Make sure you're using the same Python
which python
which pip

# Install to specific Python version
python3.12 -m pip install -r requirements.txt

# Run with specific Python
python3.12 main.py
```

---

## Platform-Specific Instructions

### macOS

**Recommended setup:**
```bash
# Install Homebrew (if not installed)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Install Python 3.12
brew install python@3.12

# Create virtual environment
python3.12 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# If XGBoost fails, install OpenMP
brew install libomp
pip install --force-reinstall xgboost
```

---

### Windows

**Recommended setup:**
```bash
# Download Python 3.12 from python.org
# Install with "Add Python to PATH" checked

# Open Command Prompt or PowerShell
# Create virtual environment
python -m venv venv

# Activate
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

**If you get SSL errors:**
```bash
pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements.txt
```

---

### Linux (Ubuntu/Debian)

```bash
# Install Python 3.12
sudo apt update
sudo apt install python3.12 python3.12-venv python3-pip

# Create virtual environment
python3.12 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

## Dependencies List

The project requires:

- **pandas** (>=2.0.0) - Data manipulation
- **numpy** (>=1.24.0) - Numerical computing
- **xgboost** (>=2.0.0) - Machine learning model
- **scikit-learn** (>=1.3.0) - ML utilities
- **matplotlib** (>=3.7.0) - Plotting (optional)
- **seaborn** (>=0.12.0) - Statistical visualization (optional)
- **joblib** (>=1.3.0) - Model persistence
- **python-dateutil** (>=2.8.0) - Date utilities

---

## Verification Checklist

After installation, verify:

- [ ] Python version is 3.12 (or 3.10+)
- [ ] All packages installed successfully
- [ ] `python test_imports.py` runs without errors
- [ ] Data file exists: `Bladder Machine Learning - Complete.csv`
- [ ] Can run: `python main.py`

---

## Quick Start After Installation

```bash
# Test imports
python test_imports.py

# Run main application
python main.py

# Run tests (optional)
python test/run_all_tests.py
```

---

## Getting Help

If you encounter issues:

1. Check Python version: `python --version`
2. Check pip version: `pip --version`
3. Try virtual environment
4. Check error messages carefully
5. Refer to troubleshooting section above

---

## Recommended: Virtual Environment

**Why use virtual environment?**
- ✅ Isolates project dependencies
- ✅ Prevents version conflicts
- ✅ Easy to recreate environment
- ✅ Clean uninstall (just delete folder)

**How to use:**
```bash
# Create once
python3.12 -m venv venv

# Activate every time you work
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows

# Install dependencies (once)
pip install -r requirements.txt

# Work on project...

# Deactivate when done
deactivate
```

---

## Notes

- **Python 3.12** is recommended for stability
- **Python 3.14** may have compatibility issues (too new)
- **Python 3.9 or older** may not support all features
- All commands assume you're in the project root directory
- On Windows, use backslashes `\` for paths
- On macOS/Linux, use forward slashes `/` for paths

---

**Status: Ready to install with Python 3.12!**
