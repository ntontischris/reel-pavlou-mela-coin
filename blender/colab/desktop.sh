#!/bin/bash
# Remote Blender desktop on the Colab VM, viewed in a browser:
# TurboVNC (X server, password) + VirtualGL (GPU OpenGL via EGL) + openbox + noVNC/websockify on :6080.
# Usage: bash desktop.sh <vnc_password>
set -e
PW="$1"
cd /content
export DEBIAN_FRONTEND=noninteractive
if [ ! -x /opt/TurboVNC/bin/vncserver ]; then
  apt-get -qq update
  apt-get -qq install -y openbox novnc websockify xterm x11-xserver-utils libglu1-mesa libegl1 >/dev/null
  rel() { curl -s "https://api.github.com/repos/$1/releases/latest" | grep -o "https://[^\"]*$2" | head -1; }
  curl -sL -o vgl.deb "$(rel VirtualGL/virtualgl 'virtualgl_[0-9.]*_amd64.deb')"
  curl -sL -o tvnc.deb "$(rel TurboVNC/turbovnc 'amd64.deb')"
  apt-get -qq install -y ./vgl.deb ./tvnc.deb >/dev/null
fi
mkdir -p ~/.vnc
echo "$PW" | /opt/TurboVNC/bin/vncpasswd -f > ~/.vnc/passwd
chmod 600 ~/.vnc/passwd
cat > ~/.vnc/xstartup.turbovnc <<'EOF'
#!/bin/sh
xsetroot -solid "#2b2622"
exec openbox-session
EOF
chmod +x ~/.vnc/xstartup.turbovnc
/opt/TurboVNC/bin/vncserver -kill :1 >/dev/null 2>&1 || true
/opt/TurboVNC/bin/vncserver :1 -geometry 1600x900 -depth 24 -securitytypes VNC -xstartup ~/.vnc/xstartup.turbovnc
pkill -f "websockify.*6080" || true
setsid nohup websockify --web /usr/share/novnc 6080 localhost:5901 </dev/null >/content/novnc.log 2>&1 &
echo "desktop ready"
