@echo off
echo Installing Python packages for real-time plotting...
echo.

pip install matplotlib
pip install pyserial
pip install numpy

echo.
echo Installation complete!
echo Now you can run: python real_time_plotter.py
pause