// Conduit 2 BGIB optimal token compressor.
// Token formats derived from exact local archive decoding; no proprietary code.
#include <algorithm>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <iterator>
#include <limits>
#include <stdexcept>
#include <vector>
using B=uint8_t;
struct Choice { uint8_t n,type; uint16_t dist; };
int main(int argc,char**argv) {
  if(argc!=3) return 2;
  std::ifstream in(argv[1],std::ios::binary);
  if(!in) return 3;
  std::vector<B> a((std::istreambuf_iterator<char>(in)),{});
  int n=(int)a.size();
  std::vector<int> prev(n,-1),head(65536,-1);
  std::vector<uint8_t> match(n,0),run(n,1);
  std::vector<uint16_t> distance(n,0);
  for(int i=0;i+1<n;i++) {
    unsigned k=(unsigned(a[i])<<8)|a[i+1];
    int p=head[k]; prev[i]=p;head[k]=i;
    int lim=std::min(17,n-i),best=1,dist=0;
    while(p>=0 && i-p<=2049) {
      if(i-p<2){p=prev[p];continue;}
      if(best>=lim)break;
      if(a[p+best]==a[i+best]) {
        int l=2;
        while(l<lim && a[p+l]==a[i+l]) ++l;
        if(l>best){best=l;dist=i-p;}
      }
      p=prev[p];
    }
    if(best>=2){match[i]=(B)best;distance[i]=(uint16_t)dist;}
  }
  for(int i=n-2;i>=0;--i) if(a[i]==a[i+1])run[i]=std::min<unsigned>(65,unsigned(run[i+1])+1);
  std::vector<int> cost(n+1,0);std::vector<Choice> choice(n);
  for(int i=n-1;i>=0;--i) {
    int best=std::numeric_limits<int>::max();Choice ch{1,0,0};
    // Longest available back-reference is also valid for shorter prefixes.
    for(int l=match[i];l>=2;--l) {
      int c=2+cost[i+l];if(c<best){best=c;ch={(B)l,2,distance[i]};}
    }
    for(int l=run[i];l>=2;--l) {
      int c=2+cost[i+l];if(c<best){best=c;ch={(B)l,1,0};}
    }
    for(int l=std::min(64,n-i);l>=1;--l) {
      int c=1+l+cost[i+l];if(c<best){best=c;ch={(B)l,0,0};}
    }
    cost[i]=best;choice[i]=ch;
  }
  std::ofstream out(argv[2],std::ios::binary);
  if(!out)return 4;
  for(int i=0;i<n;) {
    auto c=choice[i];
    if(c.type==0){out.put(char(c.n-1));out.write(reinterpret_cast<const char*>(&a[i]),c.n);}
    else if(c.type==1){out.put(char(0x40+c.n-2));out.put(char(a[i]));}
    else {
      const int v=((0x1001-c.dist)<<4)|(c.n-2);
      if(v<0x8000 || v>0xffff) throw std::runtime_error("distance out of range");
      out.put(char(v>>8));out.put(char(v&255));
    }
    i+=c.n;
  }
  out.close();
  std::cout<<n<<" -> "<<cost[0]<<"\n";
}

