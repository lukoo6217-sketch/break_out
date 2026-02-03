# break_out
Legacy arcade game

This is a legacy game called Missile Command. 
It was create by Claude using Python.

The right and left arrow keys control the paddle.

You will need to have python 3.11.xx installed on your pc.
Python version = 3.11.9
https://www.python.org/downloads/

# 🔍 Step 1 — Confirm what Python versions the launcher sees

Run:

```powershell
py --list
```

This will show something like:

```
Installed Pythons found by py Launcher:
 -3.14-64 *
 -3.11-64
```

If **3.11 is missing**, then the launcher truly cannot find it.

---

# 🔍 Step 2 — If Python 3.11 is missing, install it properly

You want the **official installer from python.org**, not the Microsoft Store.

Download:

**Python 3.11.9 (Windows x64 installer)**  
`https://www.python.org/downloads/release/python-3119/` [(python.org in Bing)](https://www.bing.com/search?q="https%3A%2F%2Fwww.python.org%2Fdownloads%2Frelease%2Fpython-3119%2F")

During installation:

- **Do NOT check “Add python.exe to PATH”**
- Make sure **“Install for all users”** is checked  
- Make sure **“py launcher”** is checked (it usually is)

This ensures the launcher can detect it.

After installation, verify again:

```powershell
py --list
```

You should now see:

```
-3.11-64
```

---

# 🔍 Step 3 — Recreate your venv using Python 3.11

Once the launcher sees it:

```powershell
py -3.11 -m venv venv
```

Then activate:

```powershell
.\venv\Scripts\Activate.ps1
```

Then install pygame:

```powershell
pip install pygame==2.5.2
```

This version has a prebuilt wheel for Python 3.11, so no compilation, no distutils errors.

---

It is recommended that you set up a virtual environment on your own computer.
py -3.11 -m venv venv
.\venv\Scripts\Activate.ps1
pip install pygame==2.5.2

Go to the directory that contains all of the files in your terminal.
enter "py -3.11 -m venv venv"  This creates the files to run the veirtual environment. You only need to do this once
enter ".\venv\scripts\activate"  This creates the virtual environment
Then pip install the requirements.txt file

For the first time you will need to install the requirements.txt file.
Use the following command to install all the necessary python libraries: "pip install -r requirements.txt"

After that is completed 
enter "py break_out.py"

A new window with the game should open up.
