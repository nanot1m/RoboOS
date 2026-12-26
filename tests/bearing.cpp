#include "../firmware/RoboOS/Bearing.h"
#include <cassert>
#include <random>
int main(){
 std::mt19937 rng(31);
 for(int lag=-3;lag<=3;++lag){
  Bearing b;
  int result=0;
  for(int step=0;step<4;++step){
   int16_t mono[1610],pcm[3200];
   for(auto &v:mono)v=int(rng()%10000)-5000;
   for(int i=0;i<1600;++i){
    pcm[2*i]=mono[i+4];
    pcm[2*i+1]=mono[i+4-lag];
   }
   result=b.measure(pcm,1600,100*step);
   for(int i=0;i<1600;++i)assert(pcm[i]==(mono[i+4]+mono[i+4-lag]+1)>>1);
  }
  assert(result==((lag>0)-(lag<0)));
  int16_t quiet[3200]={};
  assert(!b.measure(quiet,1600,2200));
 }
 Seek s;
 s.begin(100,0,250,1);
 assert(s.offset(2700,1)==85);
 assert(!s.offset(5300,1)&&!s.active);
 s.begin(0,0,250,0);
 assert(s.offset(1300,2)>0&&s.offset(3900,2)<0);
 assert(s.offset(4000,0)==0&&!s.active);
}
