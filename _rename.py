import io, re, pathlib
files = {
 "shopsense/run.bat": [
   ("REM  ShopSense Analytics - one-click launcher for Windows",
    "REM  E-Commerce Customer Behavior - one-click launcher for Windows"),
   ("echo   ShopSense Analytics", "echo   E-Commerce Customer Behavior"),
   ("echo [4/4] Starting ShopSense. Your browser will open in a moment...",
    "echo [4/4] Starting the app. Your browser will open in a moment..."),
   ("echo [ERROR] ShopSense stopped unexpectedly. See the messages above.",
    "echo [ERROR] The app stopped unexpectedly. See the messages above."),
 ],
 "shopsense/run.sh": [
   ("#  ShopSense Analytics - one-click launcher for macOS and Linux",
    "#  E-Commerce Customer Behavior - one-click launcher for macOS and Linux"),
   ('echo "  ShopSense Analytics"', 'echo "  E-Commerce Customer Behavior"'),
   ('echo "[4/4] Starting ShopSense. Your browser will open in a moment..."',
    'echo "[4/4] Starting the app. Your browser will open in a moment..."'),
 ],
 "shopsense/dev.bat": [
   ("REM  ShopSense Analytics - development mode",
    "REM  E-Commerce Customer Behavior - development mode"),
   ('start "ShopSense API" cmd /k', 'start "API" cmd /k'),
   ('start "ShopSense UI" cmd /k', 'start "Frontend" cmd /k'),
 ],
 "shopsense/build_exe.bat": [
   ("REM  ShopSense Analytics - build a single Windows executable",
    "REM  E-Commerce Customer Behavior - build a single Windows executable"),
   ("echo Building ShopSense.exe. This takes several minutes...",
    "echo Building the executable. This takes several minutes..."),
   ("--name ShopSense ^", "--name EcommerceCustomerBehavior ^"),
   ("echo   The executable is in dist_exe\\ShopSense.exe",
    "echo   The executable is in dist_exe\\EcommerceCustomerBehavior.exe"),
 ],
}
for path, subs in files.items():
    p = pathlib.Path(path)
    text = p.read_text(encoding="utf-8")
    for old, new in subs:
        if old not in text:
            print("MISS", path, "|", old[:60]); continue
        text = text.replace(old, new)
    p.write_text(text, encoding="utf-8", newline="")
    print("ok", path)
