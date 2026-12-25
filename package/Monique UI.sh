#!/bin/bash
source "${ZYNTHIAN_DIR:-/zynthian}/zynthian-packages/zynpackage_lib.sh"

PACKAGE_TYPE="lv2_widget"
GITHUB="dmtry3/monique.zyngui"
VERSION=""
BUNDLE="monique.zyngui.lv2"

zynpackage_main "$@"
