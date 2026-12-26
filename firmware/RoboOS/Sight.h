#pragma once
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include "img_converters.h"
#include "secrets.h"
#include "Discovery.h"
#include <atomic>
#include <Preferences.h>
#include "Levels.h"
#include "Voice.h"
struct Target {int x,y; char kind;};
QueueHandle_t targets;
std::atomic<bool> privacy{false},live{false};
std::atomic<uint32_t> captures{0},wifiFrames{0};
bool cameraOK=false;
int netError=0,reason=0;
std::atomic<int> orient{0},seeking{0};
std::atomic<int> reaction{0};
void target(String s){
 int split=s.indexOf('|');
 if(split>=0&&split+1<s.length())reaction=s[split+1];
 int x=0,y=0;
 if(s.length()&&strchr("TARNB",s[0])&&sscanf(s.c_str()+1,"%d %d",&x,&y)==2){
  Target v={constrain(x,-100,100),constrain(y,-100,100),s[0]};
  xQueueOverwrite(targets,&v);
 }
}
std::atomic<int> visible{0},state{0};
Preferences prefs;
#include "Networks.h"
Networks known;
bool profilesOK=true;
void loadProfiles(){
 if(prefs.isKey("profiles1")){
  profilesOK=prefs.getBytes("profiles1",&known,sizeof known)==sizeof known;
  return;
 }
 known.save(prefs.getString("ssid","").c_str(),prefs.getString("pw","").c_str(),prefs.getString("host","").c_str());
}
void commitProfiles(const Networks& next){
 if(profilesOK&&prefs.putBytes("profiles1",&next,sizeof next)==sizeof next){
  if(prefs.isKey("ssid")){prefs.remove("pw");prefs.remove("host");prefs.remove("ssid");}
  Serial.println("SAVED");delay(350);ESP.restart();
 }
 Serial.println("SAVE_ERROR");
}
std::atomic<int> lifePacket{-1},resting{1};
std::atomic<int> characterPacket{-1};
std::atomic<int> remoteCmd{0};
String unhex(String hex){
 String out;
 if(hex.length()%2)return out;
 for(size_t i=0;i<hex.length();i+=2){
  if(!isxdigit(hex[i])||!isxdigit(hex[i+1]))return "";
  out+=char(strtol(hex.substring(i,i+2).c_str(),nullptr,16));
 }
 return out;
}
void configure(bool forget=false){
 Serial.setTimeout(1200);
 String line=Serial.readStringUntil('\n');
 Serial.setTimeout(100);
 Networks next=known;
 if(forget){
  if(!next.erase(unhex(line).c_str())){Serial.println("NOT_FOUND");return;}
  commitProfiles(next);return;
 }
 int a=line.indexOf(' '),b=line.lastIndexOf(' ');
 if(a<2||b<=a)return;
 String name=unhex(line.substring(0,a)),key=unhex(line.substring(a+1,b)),ip=line.substring(b+1);
 IPAddress addr;
 if(!name.length()||name.length()>32||key.length()<8||key.length()>63||!addr.fromString(ip))return;
 if(!next.save(name.c_str(),key.c_str(),ip.c_str())){Serial.println("FULL");return;}
 commitProfiles(next);
}
void sight(void*){
 WiFiClientSecure net;
 net.setPreSharedKey("RoboOS",ROBO_KEY);
 net.setHandshakeTimeout(5);net.setTimeout(2500);
 uint32_t lastTry=0;
 unsigned candidates=0,tried=0;
 int selected=-1,failures=0;
 int discovered=0;
 uint32_t lastCommand=0;
 for(;;){
  delay(10);
  if(!WiFi.isConnected()){
   net.stop();live=false;Wake::disable();state=1;
   WiFi.disconnect(false,false);delay(250);
   if(!known.size()){delay(8000);continue;}
   if(!tried){
    int n=WiFi.scanNetworks(false,true);
    visible=n;candidates=0;
    for(int i=0;i<n;++i){
     int slot=known.find(WiFi.SSID(i).c_str());
     if(slot>=0)candidates|=1u<<slot;
    }
    WiFi.scanDelete();
   }
   selected=known.choose(candidates,tried);
   if(selected<0){tried=0;delay(1500);continue;}
   tried|=1u<<selected;
   failures=0;state=2;
   WiFi.begin(known.items[selected].name,known.items[selected].key);
   for(int i=0;i<120&&!WiFi.isConnected();++i)delay(100);
   continue;
  }
  if(selected<0){WiFi.disconnect(false,false);continue;}
  if(!net.connected()){
   live=false;Wake::disable();state=3;
   if(millis()-lastTry<3500)continue;
   lastTry=millis();
   discovered=0;
   String address=failures%2==0?Discovery::lookup(discovered):String("");
   if(!discovered)address=known.items[selected].host;
   if(!net.connect(address.c_str(),43821,2000)){
    char msg[100];netError=net.lastError(msg,sizeof(msg));
    if(++failures>=4 && known.size()>1){
     tried|=1u<<selected;selected=-1;WiFi.disconnect(false,false);delay(250);
    }
    continue;
   }
   tried=0;failures=0;
   lastCommand=millis();netError=0;
  }
  state=4;
  if(!net.available()){
   if(millis()-lastCommand>9000)net.stop();
   continue;
  }
  lastCommand=millis();
  char cmd=net.read();
  if(cmd=='O'||cmd=='o'||cmd=='u'||cmd=='e'){
   if(!privacy)orient=cmd=='O'?1:cmd=='o'?-1:cmd=='u'?2:3;
   continue;
  }
  if(cmd=='V'){Levels::command(net);continue;}
  if(cmd=='I'){
   String s=net.readStringUntil('\n');
   if(!privacy&&s.length()==8&&strspn(s.c_str(),"0123456789")==8)lifePacket=s.toInt();
   continue;
  }
  if(cmd=='M'){
   String s=net.readStringUntil('\n');
   if(!privacy&&s.length()==4&&strspn(s.c_str(),"0123456789")==4)characterPacket=s.toInt();
   continue;
  }
  if(cmd=='P'){Wake::disable();privacy=true;live=false;prefs.putBool("paused",true);continue;}
  if(cmd=='U'){privacy=false;prefs.putBool("paused",false);continue;}
  if(cmd=='X'){Wake::disable();continue;}
  if(cmd=='Y'||cmd=='C'){
   if(!privacy){Wake::renewed=millis();Wake::conversation=cmd=='C';}
   continue;
  }
  if(!privacy&&audioPacket(net,cmd))continue;
  if(cmd=='q'){quiet=true;voiceRequest='q';}
  if(cmd=='v')quiet=false;
  if(strchr("qvhsbdijkl012345678",cmd)){remoteCmd=cmd;continue;}
  // Frequent audio polls during speech, between full camera updates.
  if(cmd=='G'){
   if(!cameraOK||privacy){net.println("NO");continue;}
   int extra=Wake::collect();
   net.printf("J0 %d %d %d %d %d %d %d %d\n",voice.load(),meter.load(),int(quiet.load()),extra,int(Wake::running||Wake::duplex),resting.load(),known.size()*10+int(discovered),seeking.load()*10+1+(Wake::running?Wake::side.load():0));
   if(extra&&net.write(Wake::batch,extra)!=extra)net.stop();
   continue;
  }
  if(cmd!='F'){net.stop();continue;}
  if(!cameraOK||privacy){live=false;net.println("NO");continue;}
  live=true;
  if(!CoreS3.Camera.get()){net.stop();continue;}
  uint8_t* jpg=nullptr;size_t len=0;
  bool ok=frame2jpg(CoreS3.Camera.fb,65,&jpg,&len);
  CoreS3.Camera.free();
  if(ok&&!privacy){
   captures++;
   int extra=Wake::collect();
   net.printf("J%u %d %d %d %d %d %d %d %d\n",unsigned(len),voice.load(),meter.load(),int(quiet.load()),extra,int((Wake::running.load()||Wake::duplex.load())),resting.load(),known.size()*10+int(discovered),seeking.load()*10+1+(Wake::running?Wake::side.load():0));
   if(net.write(jpg,len)==len&&(!extra||net.write(Wake::batch,extra)==extra)){
    wifiFrames++;
    String result=net.readStringUntil('\n');
    if(result.length())target(result);else net.stop();
   }else net.stop();
  }else net.stop();
  free(jpg);
 }
}
void initSight(){
 prefs.begin("robo-net",false);privacy=prefs.getBool("paused",false);loadProfiles();
 targets=xQueueCreate(1,sizeof(Target));
 // GC0308 on CoreS3. Keep the latest image even while the Mac processes a frame.
 camera_config_t cfg={};
 cfg.pin_pwdn=cfg.pin_reset=cfg.pin_xclk=-1;
 cfg.pin_sccb_sda=12;cfg.pin_sccb_scl=11;
 cfg.pin_d0=39;cfg.pin_d1=40;cfg.pin_d2=41;cfg.pin_d3=42;
 cfg.pin_d4=15;cfg.pin_d5=16;cfg.pin_d6=48;cfg.pin_d7=47;
 cfg.pin_vsync=46;cfg.pin_href=38;cfg.pin_pclk=45;
 cfg.xclk_freq_hz=20000000;cfg.sccb_i2c_port=-1;
 cfg.pixel_format=PIXFORMAT_RGB565;cfg.frame_size=FRAMESIZE_QVGA;
 cfg.fb_count=2;cfg.fb_location=CAMERA_FB_IN_PSRAM;cfg.grab_mode=CAMERA_GRAB_LATEST;
 M5.In_I2C.release();
 cameraOK=esp_camera_init(&cfg)==ESP_OK;
 WiFi.persistent(false);WiFi.mode(WIFI_STA);WiFi.setAutoReconnect(false);
 WiFi.setSleep(false);WiFi.onEvent([](WiFiEvent_t e,WiFiEventInfo_t i){if(i.wifi_sta_disconnected.reason!=36)reason=i.wifi_sta_disconnected.reason;},ARDUINO_EVENT_WIFI_STA_DISCONNECTED);

 xTaskCreatePinnedToCore(sight,"vision",16384,nullptr,1,nullptr,0);
}
