@echo off
:: 文字化け対策（UTF-8モードに切り替え）
chcp 65001 > nul

echo ミラドライBotを起動しています...

:: ターミナル1: Streamlitを新しいウィンドウで起動
:: /min を付けると最小化状態で起動しますが、まずは確認用に通常起動します
start "Miradry Admin UI" cmd /k "streamlit run app.py"

:: ターミナル2: スケジューラーを新しいウィンドウで起動
start "Miradry Scheduler" cmd /k "python scheduler.py"

echo.
echo --------------------------------------------------
echo ✅ 2つのウィンドウが立ち上がりました。
echo.
echo 1. ブラウザで管理画面が開くのを待ってください。
echo 2. この黒い画面（スケジューラー）は閉じないでください。
echo --------------------------------------------------
echo.

pause