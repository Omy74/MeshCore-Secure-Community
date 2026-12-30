"""Test actual integrated BLE/other-interface routing on host, using mock endpoints."""
from pathlib import Path
import subprocess
import sys
import tempfile

upstream = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "Arduino.h").write_text("#pragma once\n#include <cstddef>\n#include <cstdint>\n")
    (d / "test.cpp").write_text(r'''
#include <cassert>
#include <vector>
#include "MultiSerialInterface.h"
class Endpoint : public BaseSerialInterface {
public:
    bool enabled=false, connected=true, accept=true;
    std::vector<uint8_t> last;
    int writes=0;
    void enable() override {enabled=true;}
    void disable() override {enabled=false;}
    bool isEnabled() const override {return enabled;}
    bool isConnected() const override {return connected;}
    bool isWriteBusy() const override {return false;}
    size_t checkRecvFrame(uint8_t*) override {return 0;}
    size_t writeFrame(const uint8_t* src,size_t len) override {
        ++writes;
        last.assign(src,src+len);
        return accept?len:0;
    }
};
int main(){
    MultiSerialInterface m;
    Endpoint bluetooth,wifi,usb;
    assert(m.addInterface(InterfaceType::Bluetooth,&bluetooth));
    assert(m.addInterface(InterfaceType::WiFi,&wifi));
    assert(m.addInterface(InterfaceType::USB,&usb));
    const uint8_t rf[]={0x88,4,0xa0,1,2};
    const uint8_t aes[]={0x88,4,0xa0,3,4};
    assert(!m.writeRxLogFrames(rf,sizeof rf,aes,sizeof aes));
    m.enable();
    assert(m.writeRxLogFrames(rf,sizeof rf,aes,sizeof aes));
    assert(bluetooth.last[3]==3 && wifi.last[3]==1 && usb.last[3]==1);
    bluetooth.accept=false;
    assert(!m.writeRxLogFrames(rf,sizeof rf,aes,sizeof aes));
    bluetooth.accept=true;
    bluetooth.connected=false;
    assert(!m.writeRxLogFrames(rf,sizeof rf,aes,sizeof aes));
    assert(bluetooth.last[3]==1);
    bluetooth.connected=true;
    int writes=wifi.writes;
    assert(m.writeRxLogFrames(rf,0,aes,sizeof aes));
    assert(wifi.writes==writes && bluetooth.last[3]==3);
    Endpoint standalone;
    standalone.enable();
    assert(!standalone.writeRxLogFrames(rf,sizeof rf,aes,sizeof aes));
    assert(standalone.last[3]==1);
}
''')
    subprocess.run(["g++", "-std=c++17", "-I", str(d), "-I",
                    str(upstream / "src/helpers"), str(d / "test.cpp"),
                    "-o", str(d / "test")], check=True)
    subprocess.run([str(d / "test")], check=True)
print("BLE-only RX log routing: OK")

# Exercise the actual integrated logRxRaw function, including consecutive
# receptions of the same cached message with different real path bytes.
# The transform is mocked here: RF/authentication logic is unchanged and separately tested.
source = (upstream / "examples/companion_radio/MyMesh.cpp").read_text()
start = source.index("void MyMesh::logRxRaw(")
end = source.index("\nbool MyMesh::isAutoAddEnabled()", start)
logfn = source[start:end]
mesh = (upstream / "src/Mesh.cpp").read_text()
mstart = mesh.index("int Mesh::makeSecureEchoBle(")
mend = mesh.index("\nvoid Mesh::removeSelfFromPath(", mstart)
matchfn = mesh[mstart:mend]
assert "uint32_t(_ms->getMillis()-echo.sent)>60000" in matchfn
assert "memcmp(echo.payload,view.payload,echo.len)!=0" in matchfn
assert "secure_group::decode(" in matchfn
assert "confirmSecureEchoBle" not in (upstream / "src/Mesh.h").read_text()
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "Arduino.h").write_text("#pragma once\n#include <cstddef>\n#include <cstdint>\n")
    (d / "multi.cpp").write_text(r'''
#include <cassert>
#include <cstring>
#include <vector>
#include "MultiSerialInterface.h"
constexpr uint8_t PUSH_CODE_LOG_RX_DATA=0x88;
class Endpoint : public BaseSerialInterface {
public:
    bool enabled=false, connected=true, accept=true;
    std::vector<std::vector<uint8_t>> frames;
    void enable() override {enabled=true;}
    void disable() override {enabled=false;}
    bool isEnabled() const override {return enabled;}
    bool isConnected() const override {return connected;}
    bool isWriteBusy() const override {return false;}
    size_t checkRecvFrame(uint8_t*) override {return 0;}
    size_t writeFrame(const uint8_t* src,size_t len) override {
        if (!accept) return 0;
        frames.emplace_back(src,src+len);
        return len;
    }
};
class MyMesh {
public:
    BaseSerialInterface* _serial;
    uint8_t out_frame[MAX_FRAME_SIZE]={};
    bool cacheValid=true;
    int makeSecureEchoBle(const uint8_t* raw,int len,uint8_t* dest,size_t capacity,int& outlen) {
        if (!cacheValid || raw[0]!=0x55 || len!=5 || capacity<5) return -1;
        memcpy(dest,raw,len);
        dest[4]=0xaa; // stand-in for authenticated local AES view
        outlen=len;
        return 0;
    }
    void confirmSecureEchoBle(int) {cacheValid=false;} // old regression fails
    void logRxRaw(float snr,float rssi,const uint8_t raw[],int len);
};
''' + logfn + r'''
int main(){
    MultiSerialInterface m;
    Endpoint bluetooth,wifi;
    assert(m.addInterface(InterfaceType::Bluetooth,&bluetooth));
    assert(m.addInterface(InterfaceType::WiFi,&wifi));
    m.enable();
    MyMesh mesh{&m};
    const uint8_t a[]={0x55,0x01,0x31,0x42,0x99};
    const uint8_t b[]={0x55,0x01,0x32,0x42,0x99};
    mesh.logRxRaw(2.0,-95,a,sizeof a);
    mesh.logRxRaw(3.0,-91,b,sizeof b);
    assert(mesh.cacheValid);
    assert(bluetooth.frames.size()==2 && wifi.frames.size()==2);
    assert(bluetooth.frames[0][5]==0x31 && bluetooth.frames[1][5]==0x32);
    assert(bluetooth.frames[0][1]==8 && bluetooth.frames[1][1]==12);
    assert(bluetooth.frames[0][2]==uint8_t(-95) && bluetooth.frames[1][2]==uint8_t(-91));
    assert(bluetooth.frames[0][7]==0xaa && bluetooth.frames[1][7]==0xaa);
    assert(!memcmp(wifi.frames[0].data()+3,a,sizeof a));
    assert(!memcmp(wifi.frames[1].data()+3,b,sizeof b));
    bluetooth.accept=false;
    mesh.logRxRaw(1,-100,b,sizeof b);
    assert(mesh.cacheValid && bluetooth.frames.size()==2 && wifi.frames.size()==3);
    bluetooth.accept=true;
    mesh.logRxRaw(1,-100,b,sizeof b);
    assert(bluetooth.frames.size()==3 && bluetooth.frames.back()[7]==0xaa);
    mesh.cacheValid=false; // stand-in for expired or evicted entry
    mesh.logRxRaw(1,-100,b,sizeof b);
    assert(bluetooth.frames.size()==4 && bluetooth.frames.back()[7]==0x99);
    assert(wifi.frames.back()[7]==0x99);
}
''')
    for board in ("HELTEC_LORA_V3", "THINKNODE_M1", "WIO_TRACKER_L1"):
        subprocess.run(["g++", "-std=c++17", "-D"+board, "-DBLE_PIN_CODE=1",
                        "-I", str(d), "-I", str(upstream / "src/helpers"),
                        str(d / "multi.cpp"), "-o", str(d / "multi")], check=True)
        subprocess.run([str(d / "multi")], check=True)
print("Multiple BLE path reports, raw Wi-Fi and cache lifetime: OK")

# Compile the actual integrated preview class with a mock display. Check
# inverse video on both OLED and e-paper, clipping, and unread queue state.
ui_root = upstream / "src/helpers/ui"
ui = (ui_root / "companion-new/UITask.cpp").read_text()
assert "addPreview(path_count, from.name, text);" in ui
assert "secure_group::classify(channel_details)" not in ui
assert "addPreview(path_count, channel_details.name, text,\n      secure_authenticated);" in ui
assert "onChannelMessageRecvWithSecurity(pkt,channel_details,text,false);" in ui
mesh = (upstream / "src/Mesh.cpp").read_text()
assert "if (len > 0) {  // success!\n            onGroupDataRecvWithSecurity(pkt, pkt->getPayloadType(), channels[j], data, len, mode > 0);" in mesh
base = (upstream / "src/helpers/BaseChatMesh.cpp").read_text()
assert "onGroupDataRecvWithSecurity(packet,type,channel,data,len,false);" in base
assert "onChannelMessageRecvWithSecurity(channel, packet, timestamp, (const char *) &data[5], secure_authenticated);" in base
companion = (upstream / "examples/companion_radio/MyMesh.cpp").read_text()
assert "_listener->onChannelMessageRecvWithSecurity(pkt, channel_details, text, secure_authenticated);" in companion
assert "onChannelMessageRecvWithSecurity(channel,pkt,timestamp,text,false);" in companion
start = ui.index("class MsgPreviewScreen : public UIScreen {")
end = ui.index("\nvoid UITask::begin(", start)
preview = ui[start:end]
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "preview.cpp").write_text(r'''
#include <cassert>
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include "UIScreen.h"
#define UI_MSG_PREVIEW_SIZE 165
namespace mesh {
class RTCClock {
public:
    uint32_t getCurrentTime() {return 100;}
};
}
struct StrHelper {
    static void strncpy(char* dst,const char* src,size_t size) {
        std::strncpy(dst,src,size-1); dst[size-1]=0;
    }
};
class UITask {
public:
    void gotoHomeScreen() {}
};
ColorVal UIColor::window_bkg=0;
ColorVal UIColor::primary_txt=1;
ColorVal UIColor::secondary_txt=1;
ColorVal UIColor::corp_blue=1;
class Screen : public DisplayDriver {
public:
    bool eink;
    ColorVal color=0;
    int x=0,y=0;
    struct Text {int x,y; ColorVal color; std::string s;};
    struct Rect {int x,y,w,h; ColorVal color;};
    std::vector<Text> texts;
    std::vector<Rect> fills;
    Screen(bool e):DisplayDriver(128,e?128:64),eink(e){}
    bool isOn() override {return true;}
    bool isEink() override {return eink;}
    void turnOn() override {}
    void turnOff() override {}
    void clear() override {}
    void startFrame(ColorVal) override {}
    void setTextSize(int n) override {assert(n==1);}
    void setColor(ColorVal c) override {color=c;}
    void setCursor(int a,int b) override {x=a;y=b;}
    void print(const char* s) override {texts.push_back({x,y,color,s});}
    void fillRect(int a,int b,int w,int h) override {fills.push_back({a,b,w,h,color});}
    void drawRect(int,int,int,int) override {}
    void drawXbm(int,int,const uint8_t*,int,int) override {}
    uint16_t getTextWidth(const char* s) override {return 6*strlen(s);}
    void endFrame() override {}
    void reset(){texts.clear();fills.clear();}
};
''' + preview + r'''
int main(){
    for(bool eink: {false,true}){
        UIColor::window_bkg=eink?0xffff:0;
        UIColor::primary_txt=UIColor::secondary_txt=UIColor::corp_blue=eink?0:1;
        Screen display(eink);
        UITask task;
        mesh::RTCClock rtc;
        MsgPreviewScreen q(&task,&rtc);
        q.addPreview(1,"<DirectContact>","direct"); // default: not Secure
        q.addPreview(2,"<LooksSecure>","ordinary",false);
        q.addPreview(3,"long_secure_channel_name","secure body",true);
        q.render(display);
        assert(display.fills.size()==1);
        auto r=display.fills[0];
        assert(r.x==0 && r.y==13 && r.w==128 && r.h==(eink?15:11));
        assert(r.color==UIColor::primary_txt);
        auto title=display.texts[2],body=display.texts[3];
        assert(title.y==14 && title.color==UIColor::window_bkg);
        assert(title.s.find("(3) long_secure")==0);
        assert(title.x+display.getTextWidth(title.s.c_str())<=128);
        assert(body.s=="secure body" && body.color==UIColor::primary_txt);
        assert(body.y==(eink?29:25));
        assert(q.handleInput(KEY_NEXT));
        display.reset(); q.render(display);
        assert(display.fills.empty() && display.texts[2].s=="(2) <LooksSecure>:");
        assert(display.texts[3].y==25 && display.texts[3].s=="ordinary");
        assert(q.handleInput(KEY_NEXT));
        display.reset(); q.render(display);
        assert(display.fills.empty() && display.texts[2].s=="(1) <DirectContact>:");
        assert(display.texts[3].s=="direct");
    }
}
''')
    subprocess.run(["g++", "-std=c++17", "-funsigned-char", "-I", str(ui_root),
                    str(d / "preview.cpp"), "-o", str(d / "preview")], check=True)
    subprocess.run([str(d / "preview")], check=True)
print("Secure preview inverse video, clipping, standard/direct and queue: OK")

# Exercise the exact receive-loop dispatch with controlled decryption outcomes.
# Wire authentication itself is exercised by the mandatory crypto gate.
start = mesh.index("        for (int j = 0; j < num; j++) {\n          // decrypt, checking MAC is valid")
end = mesh.index("        action = routeRecvPacket(pkt);", start)
dispatch = mesh[start:end]
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "rx_security.cpp").write_text(r'''
#include <cassert>
#include <cstddef>
#include <cstdint>
#include <cstring>
#define MAX_PACKET_PAYLOAD 184
struct GroupChannel { int mode; uint8_t secret[32]; };
struct Packet { uint8_t payload[184]={}; int payload_len=40; int getPayloadType(){return 5;} };
int secure_result=0, legacy_result=0, secure_calls=0, legacy_calls=0, delivered=0;
bool highlighted=false;
int groupMode(const GroupChannel& channel){return channel.mode;}
namespace secure_group {
  int decode(int, uint8_t, const uint8_t*, const uint8_t*, int, uint8_t* out, size_t){
    ++secure_calls; memset(out,1,7); return secure_result;
  }
  void wipe(uint8_t* p,size_t n){memset(p,0,n);}
}
namespace Utils {
  int MACThenDecrypt(const uint8_t*,uint8_t*,const uint8_t*,int){
    ++legacy_calls; return legacy_result;
  }
}
void onGroupDataRecvWithSecurity(Packet*,int,const GroupChannel&,uint8_t*,int,bool secure_authenticated){
  ++delivered; highlighted=secure_authenticated;
}
void receive(Packet* pkt, GroupChannel* channels, int num) {
  int i=1; uint8_t channel_hash=pkt->payload[0]; uint8_t* macAndData=&pkt->payload[i];
''' + dispatch + r'''
}
void reset(){secure_calls=legacy_calls=delivered=0;highlighted=false;}
int main(){
  Packet pkt; pkt.payload[1]=0x81; // a header byte alone is never evidence
  GroupChannel secure{1,{}},legacy{0,{}},blocked{-1,{}};
  secure_result=7; legacy_result=7; reset(); receive(&pkt,&secure,1);
  assert(secure_calls==1 && legacy_calls==0 && delivered==1 && highlighted);
  secure_result=0; reset(); receive(&pkt,&secure,1);
  assert(secure_calls==1 && legacy_calls==0 && delivered==0 && !highlighted);
  reset(); receive(&pkt,&legacy,1);
  assert(legacy_calls==1 && secure_calls==0 && delivered==1 && !highlighted);
  legacy_result=0; reset(); receive(&pkt,&legacy,1);
  assert(legacy_calls==1 && delivered==0);
  reset(); receive(&pkt,&blocked,1);
  assert(legacy_calls==0 && secure_calls==0 && delivered==0);
  GroupChannel mixed[]={secure,legacy}; legacy_result=7; reset(); receive(&pkt,mixed,2);
  assert(secure_calls==1 && legacy_calls==1 && delivered==1 && !highlighted);
}
''')
    subprocess.run(["g++", "-std=c++17", str(d / "rx_security.cpp"), "-o", str(d / "rx_security")], check=True)
    subprocess.run([str(d / "rx_security")], check=True)
print("Receive dispatch: authenticated Secure only, failed/blocked/legacy cases: OK")
