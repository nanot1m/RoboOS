#include <initializer_list>
#include <cassert>
#include <cstdint>
#include "../firmware/RoboOS/AnswerMotion.h"
int main(){
 for(int sign:{-2,-1,1,2})for(int y:{-500,0,500})for(int p:{80,250,750}){
  AnswerMotion m;
  m.start(sign,y,p,0xfffffff0u);
  int a,b;
  for(unsigned t=0;t<=1100;t+=10){
   m.target(0xfffffff0u+t,a,b);
   assert((a-y<=70)&&(y-a<=70));assert(a>=-500&&a<=500&&b>=80&&b<=750);
   if(sign>0)assert(a==y);else assert(b==p);
   if(!t)assert(a!=y||b!=p);
   if(sign<0&&y==0&&t==0)assert(a>0);
   if(sign<0&&y==0&&t==300)assert(a<0);
  }
  assert(!m.kind&&a==y&&b==p);
 }
}
