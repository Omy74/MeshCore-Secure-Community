"""Use unmodified upstream receive function. Reaching AES is a test failure."""
from pathlib import Path
src=Path('upstream/src/Utils.cpp').read_text()
start=src.index('int Utils::MACThenDecrypt(')
end=src.index('\n}',start)+2
Path('/tmp/legacy.h').write_text('''
#include <cstdlib>
constexpr int PUB_KEY_SIZE=32,CIPHER_MAC_SIZE=2,CIPHER_BLOCK_SIZE=16;
namespace Utils {
int decrypt(const uint8_t*,uint8_t*,const uint8_t*,int){std::abort();}
int MACThenDecrypt(const uint8_t*,uint8_t*,const uint8_t*,int);
}
'''+src[start:end])
