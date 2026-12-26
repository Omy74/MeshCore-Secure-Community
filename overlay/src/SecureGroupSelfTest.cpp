#include "SecureGroupCrypto.h"
#include <string.h>
// Invoke from a dedicated test harness, never from production radio traffic.
bool secureGroupSelfTest() {
  const uint8_t psk[16]={0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15};
  const uint8_t nonce[12]={0,1,2,3,4,5,6,7,8,9,10,11};
  const uint8_t aad[]={5,0x42,1};
  const uint8_t msg[]="MeshCore Secure";
  const uint8_t expectedKey[]={0x2b,0x2e,0x11,0x6a,0x56,0xc8,0x88,0x36,0xd9,0x21,0x8a,0x83,0x6e,0xc0,0x10,0x9e,0x42,0x0a,0xaa,0x9d,0x7a,0xc2,0x0b,0x8c,0x29,0xec,0xf6,0xdb,0x16,0x00,0x64,0x62};
  const uint8_t expected[]={0x38,0xff,0x0f,0x40,0x9d,0xb4,0xda,0x9c,0x7b,0x06,0x9a,0x9b,0xb8,0xfd,0x89,0x75,0x0a,0x5e,0xfc,0x9a,0x39,0xc4,0x56,0x42,0x0e,0x0f,0x5b,0x77,0x84,0xfd,0x93};
  constexpr size_t n=sizeof(msg)-1;
  uint8_t key[32], cipher[n], plain[n], tag[16];
  secure_group::deriveKey(psk,key);
  if(memcmp(key,expectedKey,32)) return false;
  if(!secure_group::seal(key,nonce,aad,sizeof(aad),msg,cipher,n,tag)) return false;
  if(memcmp(cipher,expected,n)||memcmp(tag,expected+n,16)) return false;
  if(!secure_group::open(key,nonce,aad,sizeof(aad),cipher,plain,n,tag)||memcmp(plain,msg,n)) return false;
  tag[0]^=1;
  if(secure_group::open(key,nonce,aad,sizeof(aad),cipher,plain,n,tag)) return false;
  for(size_t i=0;i<n;++i) if(plain[i]) return false;
  return true;
}
