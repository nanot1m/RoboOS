#pragma once
#include <stdint.h>
#include <math.h>
enum Mood {Idle, Happy, Curious, Love, Wow, Sad, Angry, Fear, Tired, Doze, Sleep, Off, Listen, Think, Speak};
struct Pose {float width,height,tilt,curve; int r,g,b;};
inline Pose pose(int m){
 static const Pose poses[]={
 {53,78,0,0,87,229,255},{53,14,0,-23,76,255,190},{53,78,0,0,110,175,255},
 {53,17,0,14,255,118,180},{61,95,0,0,138,150,255},{53,45,-.32,0,88,125,255},
 {53,47,.47,0,255,73,53},{34,89,0,0,209,127,255},{53,29,0,0,112,148,255},
 {53,9,0,8,66,100,147},{53,6,0,7,32,55,96},{53,4,0,0,0,0,0},
 {53,84,0,0,67,255,218},{53,56,0,0,176,112,255},{53,72,0,0,111,241,255}};
 return poses[m];
}
struct Brain {
 int m=Idle, dx=0,dy=0;
 uint32_t since=0, blink=0;
 bool sleeping=false,greeting=false,dialog=false;
 void set(int v,uint32_t now){m=v;since=now;dx=dy=0;greeting=sleeping=dialog=false;}
 void hello(uint32_t now){set(Curious,now);greeting=true;}
 void nap(uint32_t now){set(Tired,now);sleeping=true;}
 void tick(uint32_t now){
  uint32_t age=now-since;
  if(dialog)m=age<3000?Listen:age<6000?Think:age<10000?Speak:age<11000?Happy:Idle;
  else if(sleeping)m=age<2000?Tired:age<5000?Doze:age<10000?Sleep:Off;
  else if(greeting)m=age<800?Curious:age<1250?Wow:age<3050?Happy:age<4350?Love:Idle;
  else if(age>4200 && m!=Idle)set(Idle,now);
 }
 int yaw(){return dx*2;}
 int pitch(){return 250+dy+(sleeping?35:0);}
};
