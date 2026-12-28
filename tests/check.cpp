#include <initializer_list>
#include "SecureWire.h"
#include "SecurePolicy.h"
#include "/tmp/legacy.h"
#include <cassert>
#include <cstdio>
using namespace secure_group;
extern bool secureGroupSelfTest();
struct Entry { char name[32]; struct { uint8_t secret[32]; } channel; };
int main(){
 assert(secureGroupSelfTest());
 Entry table[3]={};
 Entry e={"<a>",{}};
 uint8_t pub[]={139,51,135,233,197,205,234,106,201,229,237,186,161,21,205,114};
 memcpy(e.channel.secret,pub,16); assert(classify(e)==Blocked);
 memset(e.channel.secret,0,32);
 assert(classify(e)==Blocked);
 e.channel.secret[0]=23;
 assert(classify(e)==Secure && allowed(table,3,0,e));
 table[0]=e;
 assert(!allowed(table,3,1,e));
 for(auto s: {"*a","a#","#a","*#","a","<a","a>","<",">"}) {
   strcpy(e.name,s);
   assert(classify(e)==Legacy && !allowed(table,3,1,e) && !allowed(table,3,0,e));
 }
 for(auto s: {"*a#","<>","*old#"}) {
   strcpy(e.name,s);
   assert(classify(e)==Blocked && !allowed(table,3,1,e) && !allowed(table,3,0,e));
 }
 strcpy(e.name,"<renamed>");
 assert(classify(e)==Secure && allowed(table,3,0,e) && !allowed(table,3,1,e));
 e.channel.secret[16]=1; assert(classify(e)==Blocked); e.channel.secret[16]=0;
 strcpy(e.name,"a");
 table[1]=e;
 assert(lookup(table,3,e.channel.secret)<0);
 table[1].channel.secret[0]++;
 assert(lookup(table,3,e.channel.secret)==0);
 uint8_t key[16]={7},nonce[12]={},data[155]={},wire[184],out[184];
 for(int t=5;t<=6;t++) for(int n=0;n<=155;n++){
   nonce[0]=n; nonce[1]=t;
   data[0]=n;
   size_t m=encode(t,42,key,nonce,data,n,wire,sizeof wire);
   if(!n || n>154){ assert(!m); continue; }
   assert(m==n+30+padNeeded(n) && (m-3)%16!=0);
   uint8_t legacyKey[32]={7};
   assert(Utils::MACThenDecrypt(legacyKey,out,wire+1,m-1)==0);
   assert(!encode(t,42,key,nonce,data,n,wire,m-1));
   assert(decode(t,42,key,wire,m,out,sizeof out)==n && !memcmp(out,data,n));
   assert(!decode(t,42,key,wire,m,out,n-1));
   assert(!decode(t,43,key,wire,m,out,sizeof out));
   assert(!decode(t^3,42,key,wire,m,out,sizeof out));
   key[0]^=1; assert(!decode(t,42,key,wire,m,out,sizeof out)); key[0]^=1;
   for(size_t j=0;j<m;j++){
     wire[j]^=1;
     assert(!decode(t,42,key,wire,m,out,sizeof out));
     for(auto x:out) assert(!x);
     wire[j]^=1;
   }
   assert(!decode(t,42,key,wire,m-1,out,sizeof out));
 }
 assert(!decode(5,42,key,wire,185,out,sizeof out));
 puts("PASS KAT, policy, lengths, padding, legacy exclusion, tamper, wipe");
}
