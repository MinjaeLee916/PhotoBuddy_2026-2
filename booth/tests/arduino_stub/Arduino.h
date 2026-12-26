#pragma once
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
#include <string>
#include <vector>
#define LOW 0
#define HIGH 1
#define OUTPUT 1
#define INPUT_PULLUP 2
#define PI 3.14159265358979323846
#ifndef ESP_ARDUINO_VERSION_MAJOR
#define ESP_ARDUINO_VERSION_MAJOR 3
#endif
using std::isfinite;
template<class T> T constrain(T x,T lo,T hi){return std::max(lo,std::min(hi,x));}
extern unsigned long clockMs;
extern int pins[40],duties[40];
inline unsigned long millis(){return clockMs;}
inline int digitalRead(int p){return pins[p];}
inline void digitalWrite(int p,int v){pins[p]=v;}
inline void pinMode(int,int){}
inline bool ledcWrite(int p,int d){duties[p]=d;return true;}
inline bool ledcAttachChannel(int,int,int,int){return true;}
inline double ledcSetup(int,int,int){return 1;}
inline void ledcAttachPin(int,int){}
struct SerialStub{
 std::string in;std::vector<std::string>out;
 void begin(int){}
 int available(){return in.size();}
 int read(){char c=in[0];in.erase(0,1);return c;}
 void println(const char*s){out.push_back(s);}
 template<class... A> void printf(const char*f,A...a){char b[256];snprintf(b,sizeof(b),f,a...);out.push_back(b);}
};
extern SerialStub Serial;
