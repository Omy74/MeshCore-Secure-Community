#pragma once
#include <stdint.h>
#include <stddef.h>
#include <SHA256.h>
#include <ChaChaPoly.h>

// Experimental primitive; caller must ensure nonce uniqueness per key.
namespace secure_group {
inline void wipe(void* p, size_t n) {
  volatile uint8_t* b = static_cast<volatile uint8_t*>(p);
  while (n--) *b++ = 0;
}
inline void deriveKey(const uint8_t psk[16], uint8_t key[32]) {
  const uint8_t salt[32] = {};
  const uint8_t info[] = "MeshCore-Secure/group/v1";
  uint8_t prk[32];
  SHA256 h;
  h.resetHMAC(salt, sizeof(salt));
  h.update(psk, 16);
  h.finalizeHMAC(salt, sizeof(salt), prk, sizeof(prk));
  h.resetHMAC(prk, sizeof(prk));
  h.update(info, sizeof(info)-1);
  const uint8_t counter = 1;
  h.update(&counter, 1);
  h.finalizeHMAC(prk, sizeof(prk), key, 32);
  h.clear();
  wipe(prk, sizeof(prk));
}
inline bool seal(const uint8_t key[32], const uint8_t nonce[12],
                 const uint8_t* aad, size_t aadLen,
                 const uint8_t* plain, uint8_t* cipher, size_t len,
                 uint8_t tag[16]) {
  ChaChaPoly c;
  if (!c.setKey(key, 32) || !c.setIV(nonce, 12)) return false;
  if (aadLen) c.addAuthData(aad, aadLen);
  c.encrypt(cipher, plain, len);
  c.computeTag(tag, 16);
  c.clear();
  return true;
}
inline bool open(const uint8_t key[32], const uint8_t nonce[12],
                 const uint8_t* aad, size_t aadLen,
                 const uint8_t* cipher, uint8_t* plain, size_t len,
                 const uint8_t tag[16]) {
  ChaChaPoly c;
  if (!c.setKey(key, 32) || !c.setIV(nonce, 12)) return false;
  if (aadLen) c.addAuthData(aad, aadLen);
  c.decrypt(plain, cipher, len);
  const bool valid = c.checkTag(tag, 16);
  c.clear();
  if (!valid) wipe(plain, len);
  return valid;
}
}
