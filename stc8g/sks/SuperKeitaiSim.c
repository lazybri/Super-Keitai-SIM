/* SuperKeitaiSim target composition. Exactly one profile is selected by
 * firmware_targets/<name>.c before this file is included. Keep a single
 * translation unit to retain the known-working au compiler layout. */
#ifndef SKS_TARGET_NAME
#error Include a firmware_targets entry point; no implicit target is selected
#endif
#include "firmware/common/board.h"
#if SKS_DEFAULT_MODE == SKS_MODE_AU
#include SKS_TARGET_EF_HEADER
#include SKS_TARGET_ATR_HEADER
#endif
#include "firmware/common/io.inc"
#if SKS_DEFAULT_MODE == SKS_MODE_AU
#include "firmware/common/au_lookup.inc"
#include "firmware/common/clock.inc"
#include SKS_TARGET_COMPONENT_HEADER
#else
#include "firmware/common/clock.inc"
#include "firmware/common/hal.h"
#include "firmware/common/bridge.h"
void main(void) { SKS_Main(); }
#endif
