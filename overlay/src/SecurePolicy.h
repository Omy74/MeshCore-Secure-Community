#pragma once
#include <stdint.h>
#include <string.h>
namespace secure_group {
enum Mode { Blocked=-1, Legacy=0, Secure=1 };
template<class Entry> Mode classify(const Entry& e) {
  size_t n=strnlen(e.name,32);
  if (!n || n==32) return Blocked;
  // Retired Secure syntax must fail closed, never become an AES group.
  if (n>=3 && e.name[0]=='*' && e.name[n-1]=='#') return Blocked;
  if (n<2 || e.name[0]!='<' || e.name[n-1]!='>') return Legacy;
  if (n<3) return Blocked;
  static const uint8_t pub[]={139,51,135,233,197,205,234,106,201,229,237,186,161,21,205,114};
  static const uint8_t zero[16]={};
  auto k=e.channel.secret;
  if (!memcmp(k,zero,16) || !memcmp(k,pub,16) || memcmp(k+16,zero,16)) return Blocked;
  return Secure;
}
template<class Entry> int lookup(const Entry* entries, int count, const uint8_t* key) {
  int found=-1;
  for (int i=0;i<count;i++) {
    auto& e=entries[i];
    if (!e.name[0] || memcmp(e.channel.secret,key,16)) continue;
    if (classify(e)==Blocked) return -1;
    if (found>=0 && (classify(e)==Secure || classify(entries[found])==Secure)) return -1;
    if (found<0 || memcmp(entries[found].channel.secret,key,32)) found=i;
  }
  return found>=0 && !memcmp(entries[found].channel.secret,key,32) ? found : -1;
}
template<class Entry> bool allowed(const Entry* entries,int count,int slot,const Entry& next) {
  if (slot<0 || slot>=count) return false;
  if (!next.name[0]) return true;
  Mode mode=classify(next);
  if (mode==Blocked) return false;
  for (int i=0;i<count;i++) {
    auto& old=entries[i];
    if (!old.name[0] || memcmp(old.channel.secret,next.channel.secret,16)) continue;
    Mode prev=classify(old);
    if (prev!=mode || (mode==Secure && i!=slot)) return false;
  }
  return true;
}
}
