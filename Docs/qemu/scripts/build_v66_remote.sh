#!/bin/bash
set -euo pipefail

PROJECT=/root/lianhuo/kks_arm64_build/ExportedProject
APK=/root/lianhuo/kks_android_port/KoikatsuSunshine_arm64_zh_static_v66.apk
MAP="$PROJECT/Assets/Resources/Localization/ja_zh_runtime.txt"
BUNDLE_LIST="$PROJECT/Tools/localization_bundle_list.txt"
REPORT=/root/lianhuo/localization_audit_v66_build.jsonl

cd "$PROJECT"

rm -f Library/ScriptAssemblies/Assembly-CSharp.dll Library/ScriptAssemblies/Assembly-CSharp.pdb
rm -f Library/PlayerScriptAssemblies/Assembly-CSharp.dll Library/PlayerScriptAssemblies/Assembly-CSharp.pdb
rm -rf Library/il2cpp_android_arm64-v8a Temp Library/Bee

export DOTNET_SYSTEM_GLOBALIZATION_INVARIANT=1
export COMPlus_ReadyToRun=0
export ANDROID_SDK_ROOT=/opt/android-sdk
export ANDROID_HOME=/opt/android-sdk
export ANDROID_NDK_HOME=/opt/android-sdk/ndk/19.0.5232133
export ANDROID_NDK_ROOT=/opt/android-sdk/ndk/19.0.5232133
export JAVA_HOME=/opt/jdk8
export PATH=/opt/jdk8/bin:$PATH
export LD_LIBRARY_PATH="$PROJECT/Assets/Plugins/x86_64:${LD_LIBRARY_PATH:-}"
export KKS_APK_PATH="$APK"
export KKS_VERSION_CODE=69

/root/Knight/.venv/bin/python Tools/audit_localization.py \
  --project "$PROJECT" \
  --map "$MAP" \
  --data /root/lianhuo/kks_emulator_data \
  --bundle-list "$BUNDLE_LIST" \
  --report "$REPORT" \
  --fail

/opt/unity-2019.4.9f1/Editor/Unity \
  -projectPath "$PROJECT" \
  -buildTarget Android \
  -batchmode \
  -nographics \
  -quit \
  -executeMethod KKSAndroidBuildArm64.BuildArm64 \
  -logFile /root/lianhuo/UNITY_BUILD_v66.log

test -s "$APK"
sha256sum "$APK" | tee /root/lianhuo/UNITY_BUILD_v66.sha256
