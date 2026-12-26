#include <M5CoreS3.h>
#include <M5StackChan.h>
#include "Behavior.h"
#include "Sight.h"
#include "AnswerMotion.h"
AnswerMotion gesture;
int minYaw,maxYaw,minPitch,maxPitch;
#include "Character.h"
Character soul;
int energy=70,warmth=50,impulse=0;
uint32_t impulseStart=0,lifeAt=0;
float pulse=0;
int face=Idle;
Brain brain;
bool tracking=false,away=false,manualSleep=false;
uint32_t seenAt=0,followAt=0,awayAt=0,manualAt=0;
Seek seek;
bool pet=false;
int followYaw=0,followPitch=250,eyeX=0,eyeY=0;
uint32_t acquiredAt=0;
void follow(uint32_t now){
 Target t;
 if(xQueueReceive(targets,&t,0)){
  if(t.kind=='N'){
   if(!away){awayAt=now;away=true;}
   tracking=pet=false;
  }else if(!privacy&&!manualSleep&&(!manualAt||now-manualAt>(brain.dialog?11000:4300))){
   if(gesture.kind||(t.kind=='B'&&seek.active))return;
   bool newPet=t.kind=='B'&&!pet;
   pet=t.kind=='B';
   seek.active=false;
   if(newPet&&voice==Rest&&!brain.sleeping)brain.set(Curious,now);
   if(!tracking){
    acquiredAt=now;followAt=now-500;
    followYaw=constrain(M5StackChan.Motion.getCurrentYawAngle(),-500,500);
    followPitch=constrain(M5StackChan.Motion.getCurrentPitchAngle(),80,750);
   }
   if(voice==Rest&&(t.kind=='A'||brain.sleeping))brain.hello(now);
   if(voice==Rest&&t.kind=='R')brain.set(Happy,now);
   tracking=true;away=false;seenAt=now;
   eyeX=Tracking::gaze(t.x);eyeY=constrain(t.y/2,-28,28);
   if(now-followAt>=380){
    followYaw=Tracking::yaw(followYaw,pet?t.x*3/4:t.x);
    followPitch=Tracking::pitch(followPitch,t.y);
    followAt=now;
   }
  }
 }
 if(privacy)away=false;
 if(tracking&&now-seenAt>700)eyeX=eyeY=0;
 if(now-seenAt>4500||privacy)tracking=false;
 if(voice==Rest&&away&&!manualSleep&&!brain.sleeping&&!privacy&&now-awayAt>180000&&live)brain.nap(now);
}

M5Canvas screen(&M5.Display);
Pose p=pose(Idle);
float gx=0,gy=0;
bool motors=true,pressed=false,ready=false;
uint32_t lookAt=0,nextBlink=1800,lastLed=0,lastDraw=0,lastHead=0,frames=0;
int lastMood=-1;
void chirp(int m){
 if(Wake::running||quiet||voice!=Rest||brain.sleeping)return;
 int hz=(m==Love?740:m==Happy?1220:m==Wow?980:m==Curious?820:0);
 if(hz)M5.Speaker.tone(hz+random(-50,51),m==Love?125:65);
}
void eye(int sign,float blink,float breath){
 int cx=160+gx+sign*56,cy=120+gy+breath*2;
 float half=p.width*.5f,H=(p.height*((face==Curious||(face==Speak&&soul.feeling==Curious))?1+sign*.23:1)+breath*1.5)*blink*.5f;
 H=fmaxf(H,1.5);
 float radius=.74*fminf(half,H);
 for(int layer=4;layer>=0;--layer){
  int pad=layer*2;
  float k=layer?.19f/layer:1;
  auto color=screen.color565(p.r*k,p.g*k,p.b*k);
  for(int u=-int(half)-pad;u<=int(half)+pad;u++){
   float q=fmaxf(0,abs(u)-half+radius);
   float len=H-radius+sqrtf(fmaxf(0,(radius+pad)*(radius+pad)-q*q));
   float v=cy+blink*(-sign*p.tilt*u+p.curve*(.5f-u*u/(half*half)));
   screen.drawFastVLine(cx+u,int(v-len),int(2*len)+1,color);
  }
 }
}
uint32_t winkAt=0,freezeAt=0,pointAt=0;
int pointX=0;
void render(uint32_t now){
 auto dest=soul.style(face,now);
 if(face==Idle&&!privacy&&lifeAt&&now-lifeAt<20000){
  dest.height+=(energy-65)*.055f+1.4f*sinf(now*.002f);
  dest.r=constrain(dest.r+warmth*32/100,0,255);
  if(impulse==3)dest.curve+=9*pulse;
  if(impulse==4)dest.height+=9*pulse;
  if(impulse==5)dest.height-=10*pulse;
 }
 #define EASE(field) p.field+=(dest.field-p.field)*.28f
 EASE(width); EASE(height); EASE(tilt); EASE(curve); EASE(r); EASE(g); EASE(b);
 #undef EASE
 int glance=roundf((impulse==1?-18:impulse==2?18:0)*pulse);
 int rise=roundf((impulse==5?7:-8)*pulse);
 if(face==Think){
  float t=float(now-soul.changed);
  glance=roundf(15*sinf(t*.003f));rise=-12;
 }
 gx+=(constrain(brain.dx+glance,-42,42)-gx)*.21;gy+=(constrain(brain.dy+rise,-32,32)-gy)*.21;
 float breath=sinf(now*.0026f);
 float bl=brain.sleeping?1:fminf(1,fabsf(float(now-brain.blink)-90)/90);
 screen.fillScreen(0);
 if(brain.m!=Off){
  eye(-1,winkAt&&now-winkAt<340?.08f:bl,breath);eye(1,bl,breath);
  if(face>=Listen)for(int j=-4;j<=4;j++){
   int h=4+fabsf(sinf(.006f*now+j*.8f))*(face==Speak?19:8);
   screen.fillRect(158+j*9,194-h/2,4,h,screen.color565(p.r,p.g,p.b));
  }
  if(brain.m==Love||(face==Speak&&soul.feeling==Love)){
   auto pink=screen.color565(255,97,163);
   screen.fillCircle(259,43,6,pink);screen.fillCircle(269,43,6,pink);
   screen.fillTriangle(253,44,275,44,264,57,pink);
  }else if(brain.m==Curious||brain.m==Wow||brain.m==Sleep){
   screen.setTextColor(screen.color565(p.r,p.g,p.b));
   screen.drawString(brain.m==Curious?"?":brain.m==Wow?"!":"zz",253,32+breath*3,4);
  }
 }
 if(Wake::running||Wake::duplex)screen.fillCircle(13,13,5,Wake::conversation?0xfac0:0x65ff);
 if(voice==Listening){
  screen.fillCircle(13,13,6,0xfac0);
  screen.fillRoundRect(60,220,min(200,2+meter.load()/8),5,2,0xfac0);
 }
 if(live&&!privacy)screen.fillCircle(307,12,4,0x07ef);
 screen.pushSprite(0,0);frames++;
}
void setup(){
 M5StackChan.begin();Serial.begin(115200);Serial.setTxTimeoutMs(300);
 M5StackChan.Motion.setAutoAngleSyncEnabled(false);
 Levels::init();M5.Display.setBrightness(Levels::light());
 screen.setColorDepth(16);
 ready=screen.createSprite(320,240)!=nullptr;
 M5.Speaker.begin();M5.Speaker.setVolume(Levels::toneLevel());
 Wake::init();initVoice();initSight();Serial.setTimeout(100);randomSeed(esp_random());brain.hello(millis());
}
void beginGesture(int sign,uint32_t now){
 if(!sign||!motors||privacy||state!=4||(freezeAt&&now-freezeAt<=3500))return;
 minYaw=maxYaw=M5StackChan.Motion.getCurrentYawAngle();
 minPitch=maxPitch=M5StackChan.Motion.getCurrentPitchAngle();
 gesture.start(sign,minYaw,minPitch,now);
}
void loop(){
 M5StackChan.update();uint32_t now=millis();
 int packet=lifePacket.exchange(-1);
 if(packet>=0){
  energy=packet/100000;warmth=packet/100%1000;lifeAt=now;
  if(packet%10==0)impulse=0;
  else if(packet/10%10){impulse=packet/10%10;impulseStart=now;}
 }
 int update=characterPacket.exchange(-1);
 if(privacy||state!=4)soul=Character();
 else if(update>=0)soul.read(update,now);
 int cmd=remoteCmd.exchange(0);
 if(!cmd&&Serial.available()){
  cmd=Serial.read();
  if(cmd=='^'){configure(true);cmd=0;}
 }
 if(cmd>0){
  if(cmd=='W')configure();
  if(strchr("ijkl",cmd)&&voice==Rest&&!gesture.kind&&!brain.sleeping&&!quiet)
   beginGesture(cmd=='i'?1:cmd=='j'?-1:cmd=='k'?2:-2,now);
  if(cmd=='$')Serial.printf("Levels volume=%d brightness=%d pwm=%d saved=%u\n",Levels::volume(),Levels::brightness(),Levels::backlight,Levels::saved);
  if(cmd=='&')Serial.printf("Character day=%d feeling=%d attention=%d face=%d lift=%d\n",soul.day,soul.feeling,soul.attention,face,soul.lift(now));
  if(cmd=='@')Serial.printf("Spatial stereo=%d diff=%d side=%d seek=%d offset=%d tracking=%d pet=%d\n",int(M5.Mic.config().stereo),Wake::bearing.distinct,Wake::side.load(),int(seek.active),seeking.load(),tracking,pet);
  if(cmd=='~')Serial.printf("Life energy=%d warmth=%d impulse=%d age=%lu\n",energy,warmth,impulse,now-lifeAt);
  if(cmd=='%')Serial.printf("Motion yaw=%d..%d pitch=%d..%d\n",minYaw,maxYaw,minPitch,maxPitch);
  if(cmd=='#')Serial.printf("Voice phase=%d wake=%d packets=%lu blocks=%u peak=%d speaker=%d played=%lu bytes=%u\n",voice.load(),int((Wake::running.load()||Wake::duplex.load())),Wake::produced.load(),unsigned(blocks),micPeak.load(),M5.Speaker.isPlaying(),playedCount,unsigned(playBytes));


  if(cmd=='P'){privacy=true;tracking=away=false;prefs.putBool("paused",true);}
  if(cmd=='U'){privacy=false;prefs.putBool("paused",false);}
  if(cmd=='!' )Serial.printf("Sight setup=1 multi=1 camera=%d wifi=%d stage=%d networks=%d saved=%d reason=%d err=%d capture=%lu wireless=%lu tracking=%d private=%d x=%d y=%d target=%d,%d\n",cameraOK,WiFi.status(),state.load(),visible.load(),known.size(),reason,netError,captures.load(),wifiFrames.load(),tracking,privacy.load(),brain.dx,brain.dy,followYaw,followPitch);
  if(strchr("dsh012345678",cmd)){manualAt=now;tracking=away=false;manualSleep=cmd=='s';}
  if(cmd=='?')Serial.printf("RoboOS 1.4.0 ms=%lu frames=%lu mood=%d screen=%dx%d ram=%u yaw=%d pitch=%d quiet=%d motors=%d\n",now,frames,brain.m,M5.Display.width(),M5.Display.height(),ESP.getPsramSize(),M5StackChan.Motion.getCurrentYawAngle(),M5StackChan.Motion.getCurrentPitchAngle(),int(quiet.load()),motors);
  if(cmd=='d'){brain.set(Listen,now);brain.dialog=true;}
  if(cmd=='b')brain.blink=now;
  if(cmd=='s')brain.nap(now);
  if(cmd=='h')brain.hello(now);
  if(cmd=='q')quiet=true;
  if(cmd=='v')quiet=false;
  if(cmd=='x')motors=false;
  if(cmd=='g')motors=true;
  if(cmd>='0'&&cmd<='8')brain.set(cmd-'0',now);
 }
 follow(now);
 auto t=M5.Touch.getDetail();
 bool top=M5StackChan.TouchSensor.isPressed();
 static int oldVoice=Rest;
 voiceTick(now,top,state==4,privacy);
 int v=voice.load();
 if(oldVoice!=v){
  if(v==Playing)beginGesture(answerSign,now);
  if(v!=Rest){manualSleep=false;away=false;}
  brain.set(v==Listening?Listen:v==Playing?Speak:v==AudioFault?Sad:v==Rest?Idle:Think,now);
  oldVoice=v;
 }
 if(v==Rest&&((top&&!pressed)||t.isPressed())){manualAt=now;tracking=away=manualSleep=false;}
 if(v==Rest&&top&&!pressed){if(brain.sleeping)brain.hello(now);else brain.set(Love,now);}
 pressed=top;
 if(v==Rest&&t.isPressed()){
  brain.set(Curious,now);brain.dx=constrain((t.x-160)/3,-40,40);brain.dy=constrain((t.y-120)/3,-32,32);lookAt=now;
 }
 if(v==Rest)brain.tick(now);
 int request=orient.exchange(0);
 bool allowSeek=state==4&&!privacy&&!quiet&&motors&&soul.motion&&!gesture.kind&&!manualSleep
   &&(!manualAt||now-manualAt>4300)&&(!freezeAt||now-freezeAt>3500)&&v!=Listening;
 if(!allowSeek||request==3||(tracking&&!pet&&now-seenAt<850))seek.active=false;
 else if(request){
  seek.begin(now,constrain(M5StackChan.Motion.getCurrentYawAngle(),-500,500),
             constrain(M5StackChan.Motion.getCurrentPitchAngle(),80,750),request==2?0:request);
  tracking=pet=away=false;
  if(brain.sleeping)brain.set(Listen,now);
 }
 bool wasSeeking=seeking.load();
 int sweep=seek.offset(now,soul.motion);
 seeking=seek.active;
 if(seek.active){brain.dx=Tracking::gaze(sweep/2);brain.dy=0;}
 else if(wasSeeking&&!tracking)brain.dx=brain.dy=0;
 if(tracking){brain.dx=eyeX;brain.dy=eyeY;}
 int event=reaction.exchange(0);
 if(v==Rest&&!privacy&&!brain.sleeping&&!manualSleep&&!brain.dialog&&event){
  switch(event){
   case 'W': brain.hello(now);break;
   case 'H': case 'K': brain.set(Love,now);break;
   case '+': brain.set(Happy,now);break;
   case '-': brain.set(Sad,now);break;
   case 'V': winkAt=now;break;
   case 'S': freezeAt=now;M5StackChan.Motion.stop();brain.set(Idle,now);break;
   case 'Q': quiet=true;brain.blink=now;break;
   case '<':case '>':pointAt=now;pointX=event=='<'?-36:36;break;
  }
 }
 if(pointAt&&now-pointAt<1300)brain.dx=pointX;
 Levels::tick(now,brain.sleeping,brain.m==Off,v==Playing&&!Duplex::started);
 if(brain.m!=lastMood){

  lastMood=brain.m;chirp(lastMood);
 }
 if(now-nextBlink<0x80000000u){brain.blink=now;nextBlink=now+random(2200,6400);}
 if((!lifeAt||now-lifeAt>20000) && !tracking && !soul.attention && brain.m==Idle && now-lookAt>6500 && now-brain.since>1100){
  int choice=soul.day==3?3:random(10);brain.set(choice<2?Curious:choice==2?Happy:choice==3?Tired:Idle,now);
  brain.dx=random(-32,33);brain.dy=random(-18,19);lookAt=now;
 }
 face=brain.m;
 if(!privacy&&!brain.sleeping&&!brain.dialog&&v==Rest&&!manualSleep){
  if(soul.thinking(now))face=Think;
  else if(soul.attention==2&&now-soul.received<3500)face=Listen;
 }
 resting=brain.sleeping||manualSleep||brain.dialog||face!=Idle||gesture.kind;
 if(seek.active||resting||privacy||quiet||v!=Rest||now-lifeAt>20000||now-impulseStart>=3600)impulse=0;
 pulse=impulse?sinf((now-impulseStart)*.000872665f):0;
 static int previousLift=0;
 int lift=face==Think&&!quiet&&!gesture.kind?soul.lift(now):0;
 if(gesture.kind&&(privacy||quiet||!motors||state!=4||v==Listening||brain.sleeping||(freezeAt&&now-freezeAt<=3500))){
  gesture.kind=0;
  M5StackChan.Motion.stop();
 }
 if(v!=Listening&&motors&&(!freezeAt||now-freezeAt>3500)&&(gesture.kind||lift!=previousLift||(now-lastHead>(seek.active?140:tracking?110:950)&&(tracking?now-acquiredAt>135:now-lookAt>210)))&&brain.m!=Off){
  static int yaw=999,pitch=999;
  int a=tracking?followYaw:brain.yaw(),b=tracking?followPitch:brain.pitch();
  if(seek.active){a=constrain(seek.base+sweep,-500,500);b=seek.pitch;lift=0;}
  if(!tracking&&!seek.active&&soul.motion&&(impulse==1||impulse==2))
   a+=(impulse==1?-1:1)*int(30*pulse);
  if(lift)b=constrain(b+lift,80,750);
  previousLift=lift;
  bool moving=gesture.kind!=0;
  int speed=moving?gesture.speed():tracking?510:280;
  if(moving){
   int y=M5StackChan.Motion.getCurrentYawAngle(),p=M5StackChan.Motion.getCurrentPitchAngle();
   minYaw=min(minYaw,y);maxYaw=max(maxYaw,y);
   minPitch=min(minPitch,p);maxPitch=max(maxPitch,p);
   gesture.target(now,a,b);
  }
  if(a!=yaw||b!=pitch){
   yaw=a;pitch=b;M5StackChan.Motion.move(yaw,pitch,speed);
  }
  lastHead=now;
 }
 if(now-lastLed>=85){
  for(int i=0;i<12;i++){
   float k=brain.m==Off?0:(.09+.055*sinf(now*.004-i*.6));
   if((Wake::running||Wake::duplex)&&i==11)M5StackChan.setRgbColor(i,Wake::conversation?55:0,18,Wake::conversation?0:42);else if(v==Listening&&i>0)M5StackChan.setRgbColor(i,48,13,0);else if(i==0 && live && !privacy)M5StackChan.setRgbColor(i,0,36,13);else M5StackChan.setRgbColor(i,p.r*k,p.g*k,p.b*k);
  }
  M5StackChan.refreshRgb();lastLed=now;
 }
 if(ready&&now-lastDraw>32&&(brain.m!=Off||now-lastDraw>900)){render(now);lastDraw=now;}
 delay(3);
}
