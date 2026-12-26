#pragma once
#include "SecureGroupCrypto.h"
#include <string.h>
namespace secure_group {
constexpr size_t limit = 154;
inline bool padNeeded(size_t n) { return (n+27)%16 == 0; }

// Caller supplies disjoint buffers. Return 0 on failure.
inline size_t encode(uint8_t type, uint8_t hash, const uint8_t* secret,
                     const uint8_t* nonce, const uint8_t* data, size_t n,
                     uint8_t* out, size_t capacity) {
  if (!n || n>limit) return 0;
  bool pad=padNeeded(n);
  size_t m=n+pad;
  if (m>limit || m+30>capacity) return 0;
  uint8_t aad[]={type,hash,uint8_t(pad?0x81:1)};
  out[0]=hash;
  out[1]=aad[2];
  memcpy(out+2,nonce,12);
  uint8_t key[32], plain[limit]={};
  memcpy(plain,data,n);
  deriveKey(secret,key);
  bool ok=seal(key,nonce,aad,3,plain,out+14,m,out+14+m);
  wipe(key,sizeof key);
  wipe(plain,sizeof plain);
  if (!ok) wipe(out,m+30);
  return ok ? m+30 : 0;
}
inline size_t decode(uint8_t type, uint8_t hash, const uint8_t* secret,
                     const uint8_t* in, size_t total, uint8_t* out, size_t capacity) {
  wipe(out,capacity);
  if (total<=30 || total>184 || (total-3)%16==0 || in[0]!=hash) return 0;
  if (in[1]!=1 && in[1]!=0x81) return 0;
  size_t m=total-30;
  bool pad=in[1]==0x81;
  size_t n=m-pad;
  if (!n || pad!=padNeeded(n) || capacity<m) return 0;
  uint8_t aad[]={type,hash,in[1]}, key[32];
  deriveKey(secret,key);
  bool ok=open(key,in+2,aad,3,in+14,out,m,in+14+m);
  wipe(key,sizeof key);
  if (!ok || (pad && out[n]!=0)) {
    wipe(out,capacity);
    return 0;
  }
  return n;
}
}
