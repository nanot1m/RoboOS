#pragma once
#include <stdint.h>
#include <math.h>
// Positive lag means channel 0 leads channel 1. Ignore echoes and weak signals.
struct Bearing {
 int votes[6]={},cursor=0;
 uint32_t last=0;
 int direction=0,distinct=0;
 int measure(int16_t *pcm,int count,uint32_t now){
  float scores[9]={},power=0;
  int differences=0;
  for(int i=5;i<count-4;++i){
   int a=pcm[2*i]-pcm[2*i-2];
   differences+=pcm[2*i]!=pcm[2*i+1];
   power+=float(a)*a;
   for(int j=0;j<9;++j){
    int k=2*(i+j-4)+1;
    scores[j]+=float(a)*(pcm[k]-pcm[k-2]);
   }
  }
  distinct=differences;
  float other=0;
  for(int i=0;i<count;++i){
   if(i){float d=pcm[2*i+1]-pcm[2*i-1];other+=d*d;}
   pcm[i]=(int(pcm[2*i])+pcm[2*i+1]+1)>>1;
  }
  int best=0;
  for(int i=1;i<9;++i)if(scores[i]>scores[best])best=i;
  int vote=0;
  if(power>count*6400.f&&other>count*6400.f&&scores[best]>.48f*sqrtf(power*other)
     && scores[best]-scores[4]>.035f*sqrtf(power*other))
   vote=best>4?1:-1;
  votes[cursor++%6]=vote;
  int sum=0;
  for(int v:votes)sum+=v;
  if(vote && abs(sum)>=2 && vote*sum>0){last=now;direction=vote;}
  return now-last<1700?direction:0;
 }
};

struct Seek {
 uint32_t start=0;
 int base=0,side=0,pitch=250;
 bool active=false;
 void begin(uint32_t now,int yaw,int tilt,int sign){
  start=now;base=yaw;pitch=tilt;side=sign;active=true;
 }
 int offset(uint32_t now,int level){
  uint32_t age=now-start;
  if(age>=5200||!level)active=false;
  if(!active)return 0;
  int span=level==1?85:150;
  float t=age/5200.f;
  if(side)return int(side*span*sinf(3.141593f*t));
  return int(span*.72f*sinf(6.283185f*t));
 }
};
