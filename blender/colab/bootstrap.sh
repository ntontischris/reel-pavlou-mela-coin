#!/bin/bash
# Fresh Colab GPU VM → Blender 4.5.5, cloudflared, NVIDIA EGL/Vulkan configs. Idempotent.
set -e
cd /content
if [ ! -x /content/blender/blender ]; then
  curl -sL -o blender.tar.xz https://download.blender.org/release/Blender4.5/blender-4.5.5-linux-x64.tar.xz
  tar -xf blender.tar.xz && mv blender-4.5.5-linux-x64 blender && rm blender.tar.xz
fi
if [ ! -x /content/cloudflared ]; then
  curl -sL -o cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64
  chmod +x cloudflared
fi
mkdir -p /etc/vulkan/icd.d /usr/share/glvnd/egl_vendor.d
echo '{"file_format_version":"1.0.0","ICD":{"library_path":"/usr/lib64-nvidia/libGLX_nvidia.so.0","api_version":"1.3"}}' > /etc/vulkan/icd.d/nvidia_icd.json
echo '{"file_format_version":"1.0.0","ICD":{"library_path":"libEGL_nvidia.so.0"}}' > /usr/share/glvnd/egl_vendor.d/10_nvidia.json
echo /usr/lib64-nvidia > /etc/ld.so.conf.d/nvidia.conf && ldconfig
apt-get -qq install -y libxi6 libxkbcommon0 libxxf86vm1 libxfixes3 libxrender1 libsm6 libgl1 ffmpeg >/dev/null 2>&1 || true
mkdir -p /content/www/stills /content/motion /content/scene /content/tools
echo "bootstrap ok"
