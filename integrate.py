from pathlib import Path
from datetime import datetime, timezone
def edit(path,old,new):
 p=Path(path)
 s=p.read_text()
 assert s.count(old)==1,(path,old)
 p.write_text(s.replace(old,new))
edit('platformio.ini','rweather/Crypto @ ^0.4.0','rweather/Crypto @ 0.4.0')
edit('examples/companion_radio/MyMesh.h','"v1.19.0"','"v1.19.0c"')
# Keep the protocol's 12-byte NUL-terminated date field, with fixed English month names.
today=datetime.now(timezone.utc)
months=("Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec")
build_date=f"{today.day} {months[today.month-1]} {today.year}"
assert len(build_date.encode("ascii"))<=11
edit('examples/companion_radio/MyMesh.h','#define FIRMWARE_BUILD_DATE "3 Dec 2026"',
     f'#define FIRMWARE_BUILD_DATE "{build_date}"')

edit('src/Mesh.h','  virtual int searchChannelsByHash','  virtual int groupMode(const GroupChannel&) { return -1; }\n  virtual int searchChannelsByHash')
m='src/Mesh.cpp'
edit(m,'#include "Mesh.h"','''#include "Mesh.h"
#include "SecureWire.h"
#include "SecureNonce.h"
static_assert(MAX_PACKET_PAYLOAD==184 && PATH_HASH_SIZE==1 && CIPHER_MAC_SIZE==2 && CIPHER_BLOCK_SIZE==16,"wire format");''')
edit(m,'          int len = Utils::MACThenDecrypt(channels[j].secret, data, macAndData, pkt->payload_len - i);','''          int mode=groupMode(channels[j]);
          if (mode<0) continue;
          int len = mode ? secure_group::decode(pkt->getPayloadType(), channel_hash,
              channels[j].secret,pkt->payload,pkt->payload_len,data,sizeof data)
              : Utils::MACThenDecrypt(channels[j].secret, data, macAndData, pkt->payload_len - i);''')
edit(m,'            onGroupDataRecv(pkt, pkt->getPayloadType(), channels[j], data, len);','''            onGroupDataRecv(pkt, pkt->getPayloadType(), channels[j], data, len);
            if (mode) secure_group::wipe(data,sizeof data);''')
edit(m,'  if (data_len + 1 + CIPHER_BLOCK_SIZE-1 > MAX_PACKET_PAYLOAD) return NULL; // too long','''  int mode=groupMode(channel);
  if (mode<0) return NULL;
  if (mode) {
    uint8_t nonce[12], frame[MAX_PACKET_PAYLOAD];
    if (!data_len || data_len>secure_group::limit || !secure_group::randomNonce(nonce)) return NULL;
    size_t size=secure_group::encode(type,channel.hash[0],channel.secret,nonce,data,data_len,frame,sizeof frame);
    if (!size) return NULL;
    Packet* p=obtainNewPacket();
    if (!p) return NULL;
    p->header=type << PH_TYPE_SHIFT;
    memcpy(p->payload,frame,size);
    p->payload_len=size;
    return p;
  }
  if (data_len + 1 + CIPHER_BLOCK_SIZE-1 > MAX_PACKET_PAYLOAD) return NULL; // too long''')
h='src/helpers/BaseChatMesh.h'
edit(h,'  int searchChannelsByHash','  int groupMode(const mesh::GroupChannel& ch) override;\n  bool canSetChannel(int slot,const ChannelDetails& next);\n  int searchChannelsByHash')
b='src/helpers/BaseChatMesh.cpp'
edit(b,'#include <helpers/BaseChatMesh.h>','#include <helpers/BaseChatMesh.h>\n#include <SecurePolicy.h>\n#include <SecureWire.h>')
edit(b,'int BaseChatMesh::searchChannelsByHash','''int BaseChatMesh::groupMode(const mesh::GroupChannel& ch) {
  int index=findChannelIdx(ch);
  return index<0 ? secure_group::Blocked : secure_group::classify(channels[index]);
}
bool BaseChatMesh::canSetChannel(int slot,const ChannelDetails& next) {
  return secure_group::allowed(channels,MAX_GROUP_CHANNELS,slot,next);
}
int BaseChatMesh::searchChannelsByHash''')
edit(b,'  for (int i = 0; i < MAX_GROUP_CHANNELS; i++) {\n    if (memcmp(ch.secret, channels[i].channel.secret, sizeof(ch.secret)) == 0) return i;\n  }\n  return -1;', '  return secure_group::lookup(channels,MAX_GROUP_CHANNELS,ch.secret);')
edit(b,'  if (text_len + prefix_len > MAX_TEXT_LEN) text_len = MAX_TEXT_LEN - prefix_len;', '''  if (groupMode(channel)==secure_group::Secure &&
      (text_len>140 || 5+prefix_len+text_len>secure_group::limit)) return false;
  if (text_len + prefix_len > MAX_TEXT_LEN) text_len = MAX_TEXT_LEN - prefix_len;''')
edit(b,'  auto pkt = createGroupDatagram(PAYLOAD_TYPE_GRP_TXT, channel, temp, 5 + prefix_len + text_len);','''  if (groupMode(channel)==secure_group::Secure &&
      mesh::validUtf8PrefixLength((const char*)temp+5,prefix_len+text_len)!=size_t(prefix_len+text_len)) return false;
  auto pkt = createGroupDatagram(PAYLOAD_TYPE_GRP_TXT, channel, temp, 5 + prefix_len + text_len);
  secure_group::wipe(temp,sizeof temp);''')
edit(b,'  auto pkt = createGroupDatagram(PAYLOAD_TYPE_GRP_DATA, channel, temp, 3 + data_len);','  auto pkt = createGroupDatagram(PAYLOAD_TYPE_GRP_DATA, channel, temp, 3 + data_len);\n  secure_group::wipe(temp,sizeof temp);')
c='examples/companion_radio/MyMesh.cpp'
edit(c,'    if (setChannel(channel_idx, channel)) {','    if (canSetChannel(channel_idx, channel) && setChannel(channel_idx, channel)) {')
edit(c,'    StrHelper::strncpy(channel.name, (char *)&cmd_frame[2], 32);','''    if (!memchr(&cmd_frame[2],0,32)) {
      writeErrFrame(ERR_CODE_UNSUPPORTED_CMD);
      return;
    }
    StrHelper::strncpy(channel.name, (char *)&cmd_frame[2], 32);''')
edit(c,'      strcpy((char *)&out_frame[i], channel.name);','      memset(&out_frame[i],0,32);\n      memcpy(&out_frame[i],channel.name,strnlen(channel.name,31));')
# Disable BLE debug logging consistently across the supported companion targets.
for board in ('heltec_v3','thinknode_m1','wio-tracker-l1'):
 edit('variants/'+board+'/platformio.ini','\n  -D BLE_DEBUG_LOGGING=1','\n  -D BLE_DEBUG_LOGGING=0')
edit(c,'bool success = getChannel(channel_idx, channel);','bool success = getChannel(channel_idx, channel) && channel.name[0];')
edit(c,'    if (!getChannel(channel_idx, channel)) {','    if (!getChannel(channel_idx, channel) || !channel.name[0]) {')
edit(b,'  sprintf((char *) &temp[5], "%s: ", sender_name);','''  if (groupMode(channel)==secure_group::Secure && strnlen(sender_name,32)==32) return false;
  sprintf((char *) &temp[5], "%s: ", sender_name);''')
edit(b,'    onChannelMessageRecv(channel, packet, timestamp,','''    if (groupMode(channel)==secure_group::Secure &&
        (len<7 || mesh::validUtf8PrefixLength((const char*)data+5,len-5)!=len-5)) return;
    onChannelMessageRecv(channel, packet, timestamp,''')
edit('platformio.ini','platform = nordicnrf52\n','platform = nordicnrf52@11.1.0\n')


# Secure self-echo compatibility: retain exact outgoing authenticated wire bytes.
# Restore upstream receive/dedup path; BLE representation is only a log push.
edit('src/Mesh.h','  RTCClock* _rtc;', '''  struct SecureEcho {
    uint8_t payload[184];
    uint16_t len=0;
    uint32_t sent=0;
  };
  SecureEcho secureEchoes[8];
  uint8_t secureEchoNext=0;
  RTCClock* _rtc;''')
edit(m,'    p->payload_len=size;\n    return p;', '''    p->payload_len=size;
    if (type==PAYLOAD_TYPE_GRP_TXT) {
      auto& echo=secureEchoes[secureEchoNext];
      secureEchoNext=(secureEchoNext+1)%8;
      memcpy(echo.payload,p->payload,size);
      echo.len=size;
      echo.sent=_ms->getMillis();
    }
    return p;''')


# BLE-only compatibility, at the actual interface boundary (V3 also has Wi-Fi).
edit('src/Mesh.h','  DispatcherAction onRecvPacket(Packet* pkt) override;', '''  DispatcherAction onRecvPacket(Packet* pkt) override;
  int makeSecureEchoBle(const uint8_t* raw, int len, uint8_t* dest, size_t capacity, int& outlen);''')
edit(m,'void Mesh::removeSelfFromPath(Packet* pkt) {', '''// Only used by the companion RX log. No packet pool or radio queue is involved.
int Mesh::makeSecureEchoBle(const uint8_t* raw, int len, uint8_t* dest, size_t capacity, int& outlen) {
  outlen=0;
  if (len<6 || len>MAX_TRANS_UNIT ||
      ((raw[0] >> PH_TYPE_SHIFT) & PH_TYPE_MASK)!=PAYLOAD_TYPE_GRP_TXT ||
      (raw[0]&PH_ROUTE_MASK)>ROUTE_TYPE_FLOOD) return -1;
  Packet view;
  if (!tryParsePacket(&view,raw,len) || !view.getPathHashCount() ||
      view.payload_len<=30 || (view.payload_len-3)%16==0 ||
      !_tables->wasSeen(&view)) return -1;
  for (int slot=0;slot<8;++slot) {
    auto& echo=secureEchoes[slot];
    if (!echo.len || echo.len!=view.payload_len ||
        uint32_t(_ms->getMillis()-echo.sent)>60000 ||
        memcmp(echo.payload,view.payload,echo.len)!=0) continue;
    GroupChannel candidates[4];
    int count=searchChannelsByHash(view.payload,candidates,4);
    for (int j=0;j<count;++j) {
      auto& ch=candidates[j];
      if (groupMode(ch)!=1) continue;
      uint8_t data[MAX_PACKET_PAYLOAD];
      size_t n=secure_group::decode(PAYLOAD_TYPE_GRP_TXT,view.payload[0],
          ch.secret,view.payload,view.payload_len,data,sizeof data);
      size_t enc=3+((n+15)/16)*16;
      size_t total=2+(view.hasTransportCodes()?4:0)+view.getPathByteLen()+enc;
      if (n>=7 && (data[4]>>2)==0 && enc<=sizeof view.payload &&
          total<=capacity && total<=MAX_TRANS_UNIT) {
        // Only mutate this local parsed copy, preserving received header and path.
        secure_group::wipe(view.payload,sizeof view.payload);
        view.payload[0]=ch.hash[0];
        view.payload_len=1+Utils::encryptThenMAC(ch.secret,view.payload+1,data,n);
        secure_group::wipe(data,sizeof data);
        secure_group::wipe(candidates,sizeof candidates);
        outlen=view.writeTo(dest);
        secure_group::wipe(view.payload,sizeof view.payload);
        return slot;
      }
      secure_group::wipe(data,sizeof data);
    }
    secure_group::wipe(candidates,sizeof candidates);
    break;
  }
  return -1;
}

void Mesh::removeSelfFromPath(Packet* pkt) {''')
edit('src/helpers/BaseSerialInterface.h','  virtual size_t checkRecvFrame(uint8_t dest[]) = 0;', '''  virtual size_t checkRecvFrame(uint8_t dest[]) = 0;
  // Default interfaces receive only the original RF log.
  virtual bool writeRxLogFrames(const uint8_t* raw, size_t rawLen,
                                const uint8_t* ble, size_t bleLen) {
    if (rawLen) writeFrame(raw,rawLen);
    return false;
  }''')
edit('src/helpers/MultiSerialInterface.h','  size_t checkRecvFrame(uint8_t dest[]) override {', '''  // Same fan-out as writeFrame, but only Bluetooth may receive the AES view.
  bool writeRxLogFrames(const uint8_t* raw, size_t rawLen,
                        const uint8_t* ble, size_t bleLen) override {
    if (!_enabled) return false;
    bool accepted=false;
    for (auto iface : _interfaces) {
      if (!iface.instance || !iface.instance->isEnabled()) continue;
      if (iface.type==InterfaceType::Bluetooth && bleLen && iface.instance->isConnected()) {
        if (iface.instance->writeFrame(ble,bleLen)==bleLen) accepted=true;
      } else if (rawLen) {
        iface.instance->writeFrame(raw,rawLen);
      }
    }
    return accepted;
  }

  size_t checkRecvFrame(uint8_t dest[]) override {''')
edit(c,'void MyMesh::logRxRaw(float snr, float rssi, const uint8_t raw[], int len) {\n', '''void MyMesh::logRxRaw(float snr, float rssi, const uint8_t raw[], int len) {
#if (defined(HELTEC_LORA_V3) || defined(THINKNODE_M1) || defined(WIO_TRACKER_L1)) && defined(BLE_PIN_CODE)
  if (_serial->isConnected()) {
    uint8_t ble[MAX_FRAME_SIZE]={};
    int viewLen=0;
    int slot=makeSecureEchoBle(raw,len,ble+3,sizeof ble-3,viewLen);
    if (slot>=0) {
      ble[0]=PUSH_CODE_LOG_RX_DATA;
      ble[1]=(int8_t)(snr*4);
      ble[2]=(int8_t)rssi;
      size_t originalLen=0;
      if (len+3<=MAX_FRAME_SIZE) {
        memcpy(out_frame,ble,3);
        memcpy(out_frame+3,raw,len);
        originalLen=len+3;
      }
      // Preserve the cached self-echo until its original expiry or ring eviction.
      // Each actual relayed reception can contribute a path to the BLE app.
      _serial->writeRxLogFrames(out_frame,originalLen,ble,viewLen+3);
      memset(ble,0,sizeof ble);
      return;
    }
  }
#endif
''')


# Highlight only real Secure group previews; direct contacts and ordinary
# group origins retain the exact upstream rendering.
ui='src/helpers/ui/companion-new/UITask.cpp'
edit(ui,'    char origin[62];','    char origin[62];\n    bool secure;')
edit(ui,'  void addPreview(uint8_t path_count, const char* from_name, const char* msg) {',
     '  void addPreview(uint8_t path_count, const char* from_name, const char* msg, bool secure=false) {')
edit(ui,'    p->timestamp = _rtc->getCurrentTime();',
     '    p->timestamp = _rtc->getCurrentTime();\n    p->secure = secure;')
edit(ui,'    display.print(filtered_origin);\n\n    display.setCursor(0, 25);','''    if (p->secure) {
      // The e-paper driver uses a baseline offset; leave room for descenders.
      display.setColor(UIColor::primary_txt);
      display.fillRect(0, 13, display.width(), display.isEink() ? 15 : 11);
      display.setColor(UIColor::window_bkg);
      display.drawTextEllipsized(1, 14, display.width()-2, filtered_origin);
    } else {
      display.print(filtered_origin);
    }

    display.setCursor(0, p->secure && display.isEink() ? 29 : 25);''')
edit(ui,'  ((MsgPreviewScreen *) msg_preview)->addPreview(path_count, channel_details.name, text);',
     '''  ((MsgPreviewScreen *) msg_preview)->addPreview(path_count, channel_details.name, text,
      secure_authenticated);''')

# Carry the result of the successful receive/decrypt path, never an untrusted
# header bit or a name-based inference. Keep existing virtual callbacks usable
# by other upstream consumers; only the companion preview consumes the metadata.
mesh_cb='  virtual void onGroupDataRecv(Packet* packet, uint8_t type, const GroupChannel& channel, uint8_t* data, size_t len) { }'
edit('src/Mesh.h',mesh_cb,mesh_cb+'''\n  virtual void onGroupDataRecvWithSecurity(Packet* packet, uint8_t type, const GroupChannel& channel,
                                           uint8_t* data, size_t len, bool secure_authenticated) {
    onGroupDataRecv(packet,type,channel,data,len);
  }''')
edit(m,'            onGroupDataRecv(pkt, pkt->getPayloadType(), channels[j], data, len);',
       '            onGroupDataRecvWithSecurity(pkt, pkt->getPayloadType(), channels[j], data, len, mode > 0);')
group_cb='  void onGroupDataRecv(mesh::Packet* packet, uint8_t type, const mesh::GroupChannel& channel, uint8_t* data, size_t len) override;'
edit(h,group_cb,group_cb+'''\n  void onGroupDataRecvWithSecurity(mesh::Packet* packet, uint8_t type, const mesh::GroupChannel& channel,
                                   uint8_t* data, size_t len, bool secure_authenticated) override;''')
text_cb='  virtual void onChannelMessageRecv(const mesh::GroupChannel& channel, mesh::Packet* pkt, uint32_t timestamp, const char *text) = 0;'
edit(h,text_cb,text_cb+'''\n  virtual void onChannelMessageRecvWithSecurity(const mesh::GroupChannel& channel, mesh::Packet* pkt,
                                                uint32_t timestamp, const char* text, bool secure_authenticated) {
    onChannelMessageRecv(channel,pkt,timestamp,text);
  }''')
edit(b,'void BaseChatMesh::onGroupDataRecv(mesh::Packet* packet, uint8_t type, const mesh::GroupChannel& channel, uint8_t* data, size_t len) {','''void BaseChatMesh::onGroupDataRecv(mesh::Packet* packet, uint8_t type, const mesh::GroupChannel& channel, uint8_t* data, size_t len) {
  onGroupDataRecvWithSecurity(packet,type,channel,data,len,false);
}

void BaseChatMesh::onGroupDataRecvWithSecurity(mesh::Packet* packet, uint8_t type, const mesh::GroupChannel& channel,
                                               uint8_t* data, size_t len, bool secure_authenticated) {''')
edit(b,'    onChannelMessageRecv(channel, packet, timestamp, (const char *) &data[5]);',
       '    onChannelMessageRecvWithSecurity(channel, packet, timestamp, (const char *) &data[5], secure_authenticated);')
companion_cb='  void onChannelMessageRecv(const mesh::GroupChannel &channel, mesh::Packet *pkt, uint32_t timestamp,\n                            const char *text) override;'
edit('examples/companion_radio/MyMesh.h',companion_cb,companion_cb+'''\n  void onChannelMessageRecvWithSecurity(const mesh::GroupChannel &channel, mesh::Packet *pkt, uint32_t timestamp,
                                        const char *text, bool secure_authenticated) override;''')
edit(c,'void MyMesh::onChannelMessageRecv(const mesh::GroupChannel &channel, mesh::Packet *pkt, uint32_t timestamp,\n                                  const char *text) {','''void MyMesh::onChannelMessageRecv(const mesh::GroupChannel &channel, mesh::Packet *pkt, uint32_t timestamp,
                                  const char *text) {
  onChannelMessageRecvWithSecurity(channel,pkt,timestamp,text,false);
}

void MyMesh::onChannelMessageRecvWithSecurity(const mesh::GroupChannel &channel, mesh::Packet *pkt, uint32_t timestamp,
                                              const char *text, bool secure_authenticated) {''')
edit(c,'    _listener->onChannelMessageRecv(pkt, channel_details, text);',
       '    _listener->onChannelMessageRecvWithSecurity(pkt, channel_details, text, secure_authenticated);')
listener_cb='    virtual void onChannelMessageRecv(mesh::Packet *pkt, ChannelDetails& channel_details, const char* text) = 0;'
edit('src/helpers/MeshEventListener.h',listener_cb,listener_cb+'''\n    virtual void onChannelMessageRecvWithSecurity(mesh::Packet *pkt, ChannelDetails& channel_details,
                                                  const char* text, bool secure_authenticated) {
      onChannelMessageRecv(pkt,channel_details,text);
    }''')
ui_cb='  void onChannelMessageRecv(mesh::Packet *pkt, ChannelDetails& channel_details, const char* text) override;'
edit('src/helpers/ui/companion-new/UITask.h',ui_cb,ui_cb+'''\n  void onChannelMessageRecvWithSecurity(mesh::Packet *pkt, ChannelDetails& channel_details,
                                        const char* text, bool secure_authenticated) override;''')
edit(ui,'void UITask::onChannelMessageRecv(mesh::Packet *pkt, ChannelDetails& channel_details, const char* text) {','''void UITask::onChannelMessageRecv(mesh::Packet *pkt, ChannelDetails& channel_details, const char* text) {
  onChannelMessageRecvWithSecurity(pkt,channel_details,text,false);
}

void UITask::onChannelMessageRecvWithSecurity(mesh::Packet *pkt, ChannelDetails& channel_details,
                                              const char* text, bool secure_authenticated) {''')
