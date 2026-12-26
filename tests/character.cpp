#include "../firmware/RoboOS/Character.h"
#include <cassert>
int main(){
 Character c;
 for(int d=0;d<4;++d)for(int f=0;f<=5;++f){
  unsigned t=0xffffff80;
  c.read(d*1000+f*100+11,t);
  assert(c.day==d&&c.feeling==f&&c.thinking(t));
  assert(c.lift(t)==0&&c.lift(t+350)==23);
  c.read(d*1000+f*100+11,t+1000);
  assert(c.lift(t+1400)==0&&!c.thinking(t+5000));
  assert(c.style(Speak,t).r==pose(f?f:Speak).r);
  assert(c.style(Off,t).g==0);
  c.read(0,t);
 }
 c.read(10,0);assert(c.lift(500)==0);
 c.read(9999,100);assert(c.motion==0);
}
