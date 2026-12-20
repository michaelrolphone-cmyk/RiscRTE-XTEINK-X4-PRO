#!/bin/bash
# From the workspace described in README.md, with IDF 6.1 activated.
set -euo pipefail
export CMAKE_BUILD_PARALLEL_LEVEL=1 IDF_CCACHE_ENABLE=0
test "$(git -C "$IDF_PATH" rev-parse HEAD)" = fff9895c82d744c7237be8847347bdd1b07c6643
for repo in product runtime system utilities image_helper; do
    git -C "src/$repo" diff --quiet HEAD --
done
test ! -e candidate-125
export NATIVE_APP_CC="$HOME/.platformio/packages/toolchain-xtensa-esp32s3/bin/xtensa-esp32s3-elf-gcc"
export PYTHONDONTWRITEBYTECODE=1
python src/system/scripts/build_portable_file_browser.py \
    --resident-shell-client \
    --resident-runtime-sdk "$PWD/src/runtime/sdk/app" \
    --alarm-client \
    --home-app default.elf \
    --tagged-alarm-utilities "$PWD/src/utilities" \
    --native-time-runtime-repo "$PWD/src/runtime" \
    --touch-scrolling \
    --ble-broadcast \
    --resident-policy \
    --navigation \
    --time-profile x4-native-time \
    --stage-logs \
    --storage-capability storage.volume \
    --storage-instance 9 \
    --file-handlers \
    --return-app springboard.elf \
    --peer-files \
    --webdav-sharing \
    --shared-text-policy \
    --shared-text-input \
    --raster-snapshot \
    --display-rotation 90 \
    --output-dir "$PWD/fb" \
    --sharing-setup-instance 0 \
    --sharing-export-instance 0 \
    --sharing-entropy-instance 0 \
    --sharing-tcp-instance 0
R=$(git -C src/runtime rev-parse HEAD)
P=$(git -C src/product rev-parse HEAD)
"$IDF_PYTHON_ENV_PATH/bin/python" "$IDF_PATH/tools/idf.py" -C "$PWD/src/runtime/idf" -B "$PWD/native" \
    -D RISC_PRODUCT_PROFILE="$PWD/src/product/profiles/native-paired-125.cmake" \
    -D RISC_SOURCE_SHA="$R" -D RISC_X4_SOURCE_SHA="$P" \
    -D SDKCONFIG="$PWD/native/sdkconfig" -D CCACHE_ENABLE=0 reconfigure
cmake --build native -- -j1
here=src/product/tools/x4_bench_125
python "$here/build.py" --kit kit --sources src --files fb --firmware native/riscrte_native.bin --out candidate-125
python "$here/test_pair.py" kit candidate-125
