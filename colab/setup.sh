#!/usr/bin/env bash
# One-shot Colab setup for GPU (WebGL) rendering. Run on an L4/T4 runtime.
apt-get -qq update >/dev/null 2>&1
apt-get -qq install -y libvulkan1 vulkan-tools libnss3 libnspr4 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 \
  libxkbcommon0 libatspi2.0-0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libpango-1.0-0 libcairo2 >/dev/null 2>&1
mkdir -p /etc/vulkan/icd.d /usr/share/glvnd/egl_vendor.d
echo '{"file_format_version":"1.0.1","ICD":{"library_path":"/usr/lib64-nvidia/libGLX_nvidia.so.0","api_version":"1.4.312"}}' > /etc/vulkan/icd.d/nvidia_icd.json
echo '{"file_format_version":"1.0.0","ICD":{"library_path":"/usr/lib64-nvidia/libEGL_nvidia.so.0"}}' > /usr/share/glvnd/egl_vendor.d/10_nvidia.json
echo /usr/lib64-nvidia > /etc/ld.so.conf.d/nvidia.conf && ldconfig 2>/dev/null
npx -y hyperframes browser ensure >/dev/null 2>&1
echo "GPU: $(nvidia-smi --query-gpu=name --format=csv,noheader 2>/dev/null || echo NONE)"
echo "Vulkan: $(vulkaninfo --summary 2>/dev/null | grep -m1 deviceName | sed 's/.*= //')"
echo "setup ok"
