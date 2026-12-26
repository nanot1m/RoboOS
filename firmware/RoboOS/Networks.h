#pragma once
#include <cstring>

struct Networks {
 static constexpr int limit=8;
 struct Profile { char name[33],key[64],host[16]; };
 Profile items[limit]{};
 int size() const {
  int n=0;
  while(n<limit && items[n].name[0])++n;
  return n;
 }
 int find(const char* name) const {
  for(int i=0;i<size();++i)if(!strcmp(name,items[i].name))return i;
  return -1;
 }
 bool erase(const char* name){
  int i=find(name);
  if(i<0)return false;
  for(;i<limit-1;++i)items[i]=items[i+1];
  items[i]={};
  return true;
 }
 bool save(const char* name,const char* key,const char* host){
  if(!*name||strlen(name)>32||strlen(key)<8||strlen(key)>63||!*host||strlen(host)>15)return false;
  erase(name);
  int n=size();
  if(n==limit)return false;
  for(int i=n;i>0;--i)items[i]=items[i-1];
  items[0]={};
  strcpy(items[0].name,name);
  strcpy(items[0].key,key);
  strcpy(items[0].host,host);
  return true;
 }
 // Visible profiles first, then hidden ones. Try each at most once per round.
 int choose(unsigned visible,unsigned tried) const {
  for(int pass=0;pass<2;++pass)
   for(int i=0;i<size();++i)
    if(!(tried&(1u<<i))&&(pass||(visible&(1u<<i))))return i;
  return -1;
 }
};
