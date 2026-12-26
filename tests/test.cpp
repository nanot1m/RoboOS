#include <initializer_list>
#include "../firmware/RoboOS/Behavior.h"
#include <cassert>
int main(){
 Brain b;
 for(uint32_t start:{0u,4294967200u}){
 b.hello(start);b.tick(start+900);assert(b.m==Wow);b.tick(start+2000);assert(b.m==Happy);
 b.tick(start+4700);assert(b.m==Idle);
 b.nap(start);for(int i=0;i<12000;i+=10){b.tick(start+i);assert(b.m==(i<2000?Tired:i<5000?Doze:i<10000?Sleep:Off));}
 b.hello(start+13000);assert(!b.sleeping);
 }
 for(int i=0;i<=Speak;i++){auto p=pose(i);assert(p.width<=62 && p.height<=96);}
 for(int x=-40;x<=40;x++)for(int y=-32;y<=32;y++){b.dx=x;b.dy=y;assert(abs(b.yaw())<=80&&b.pitch()>=200&&b.pitch()<=330);}
}
