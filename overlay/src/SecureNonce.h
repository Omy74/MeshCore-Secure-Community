#pragma once
#if defined(ESP32_PLATFORM)
#include <esp_bt.h>
#include <esp_system.h>
#include <esp_random.h>
#elif defined(NRF52_PLATFORM)
#include <nrf_sdm.h>
#include <nrf_soc.h>
#else
#error No secure nonce source
#endif
namespace secure_group {
inline bool randomNonce(uint8_t* out) {
#ifdef ESP32_PLATFORM
  if (esp_bt_controller_get_status()!=ESP_BT_CONTROLLER_STATUS_ENABLED) return false;
  esp_fill_random(out,12);
  return esp_bt_controller_get_status()==ESP_BT_CONTROLLER_STATUS_ENABLED;
#else
  uint8_t enabled=0;
  return sd_softdevice_is_enabled(&enabled)==NRF_SUCCESS && enabled &&
         sd_rand_application_vector_get(out,12)==NRF_SUCCESS;
#endif
}
}
