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
