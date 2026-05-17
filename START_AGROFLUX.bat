@echo off
cd /d "C:\Users\HABIBULLO\OneDrive\Desktop\qishloq x"
call .venv\Scripts\activate
echo AgroFlux AI ishga tushmoqda...
echo Brauzerda oching: http://127.0.0.1:8000/accounts/login/
python manage.py runserver 127.0.0.1:8000
pause
