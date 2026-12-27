// Independent streaming oracle for the 200M synthetic fixture: canonical CSV only.
#include <array>
#include <cassert>
#include <charconv>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>
using L=long long;
struct Range {std::string id; int low,hi; std::array<L,4> n{};};
int main(int argc,char** argv) {
 assert(argc>=3); std::ifstream d(argv[1]); assert(d);
 std::vector<Range> ranges;
 for(Range r;d>>r.id>>r.low>>r.hi;) ranges.push_back(r);
 assert(ranges.size()==40);
 L rows=0,sessions=0,valid=0; int prev_session=0, next_pos=0, last=-1;
 std::array<L,4> all{}, per{};
 bool cart=false,pair=false;
 auto flush=[&](){
  if(prev_session==0) return;
  ++sessions; valid+=pair;
  for(auto& r:ranges) if(r.low<=prev_session&&prev_session<=r.hi)
   for(int k=0;k<4;++k) r.n[k]+=per[k];
  per={}; cart=false; pair=false; last=-1; next_pos=0;
 };
 for(int a=2;a<argc;++a){
  std::ifstream src(argv[a]); assert(src);
  std::string row; assert(std::getline(src,row)&&row=="session,ts,pos,type");
  while(std::getline(src,row)){
   auto c=row.find(','), f=row.rfind(','), p=row.rfind(',',f-1); assert(c<p&&p<f);
   int sid,pos; auto r1=std::from_chars(row.data(),row.data()+c,sid),r2=std::from_chars(row.data()+p+1,row.data()+f,pos);
   assert(r1.ptr==row.data()+c && r2.ptr==row.data()+f);
   if(sid!=prev_session){assert(prev_session==0||sid==prev_session+1);flush();prev_session=sid;}
   assert(pos==next_pos++); ++rows;
   const char x=row[f+2];
   const int k=x=='l'?0:x=='a'?1:x=='r'?2:-1;
   assert(k>=0&&row.compare(f+1,std::string::npos,k==0?"clicks":k==1?"carts":"orders")==0);
   ++all[k]; ++per[k];
   if(k==1){cart=true;if(last==0)++per[3];}
   if(k==2&&cart)pair=true;
   last=k;
  }
 }
 flush();
 std::cout<<"fixture "<<rows<<' '<<sessions<<' '<<all[0]<<' '<<all[1]<<' '<<all[2]<<'\n';
 for(auto& r:ranges){std::cout<<r.id;if(r.id[0]=='A')for(int k=0;k<3;++k) std::cout<<' '<<r.n[k];else std::cout<<' '<<r.n[3];std::cout<<'\n';}
 std::cout<<"D00 "<<sessions<<' '<<valid<<'\n';
}
