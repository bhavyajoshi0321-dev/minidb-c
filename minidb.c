#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
#include <limits.h>
_Static_assert(CHAR_BIT==8,"8-bit bytes required");
#define CAP 32768u
#define MAX 4096u
typedef struct {uint32_t key; long offset; int used;} Entry;
static Entry indexer[CAP];
static unsigned count;
static unsigned slot(uint32_t k){unsigned i=(k*UINT32_C(2654435761))&(CAP-1);while(indexer[i].used&&indexer[i].key!=k)i=(i+1)&(CAP-1);return i;}
static uint32_t dec(const unsigned char *p){return (uint32_t)p[0]|(uint32_t)p[1]<<8|(uint32_t)p[2]<<16|(uint32_t)p[3]<<24;}
static void enc(unsigned char *p,uint32_t v){for(unsigned i=0;i<4;i++)p[i]=(unsigned char)(v>>(8*i));}
static uint32_t hash(const unsigned char *p,size_t n,uint32_t h){while(n--)h=(h^*p++)*UINT32_C(16777619);return h;}
static int record(FILE *f,uint32_t *k,unsigned char *v,uint32_t *n){unsigned char h[12];size_t got=fread(h,1,12,f);if(!got&&feof(f)&&!ferror(f))return 0;if(got!=12)return -1;*k=dec(h);*n=dec(h+4);if(*n>MAX||fread(v,1,*n,f)!=*n)return -1;return dec(h+8)==hash(v,*n,hash(h,8,UINT32_C(2166136261)))?1:-1;}
static int load(FILE *f){unsigned char magic[8],v[MAX];uint32_t k,n;memset(indexer,0,sizeof indexer);count=0;rewind(f);if(fread(magic,1,8,f)!=8||memcmp(magic,"MINIDB01",8))return 0;for(;;){long off=ftell(f);int r=record(f,&k,v,&n);if(!r)return 1;if(r<0||off<0||count>=CAP/2)return 0;unsigned i=slot(k);if(indexer[i].used)return 0;indexer[i]=(Entry){k,off,1};count++;}}
static int append(FILE *f,uint32_t k,const unsigned char *v,uint32_t n){unsigned i=slot(k);if(indexer[i].used||count>=CAP/2||n>MAX)return 0;unsigned char h[12];enc(h,k);enc(h+4,n);enc(h+8,hash(v,n,hash(h,8,UINT32_C(2166136261))));if(fseek(f,0,SEEK_END))return 0;long off=ftell(f);if(off<0||fwrite(h,1,12,f)!=12||fwrite(v,1,n,f)!=n||fflush(f))return 0;indexer[i]=(Entry){k,off,1};count++;return 1;}
static int get(FILE *f,uint32_t k,int scan,unsigned char *v,uint32_t *n){uint32_t found;if(scan){if(fseek(f,8,SEEK_SET))return -1;int r;while((r=record(f,&found,v,n))==1)if(found==k)return 1;return r;}unsigned i=slot(k);if(!indexer[i].used)return 0;if(fseek(f,indexer[i].offset,SEEK_SET))return -1;return record(f,&found,v,n)==1&&found==k?1:-1;}
static int bench(void){FILE *f=tmpfile();if(!f)return 1;if(fwrite("MINIDB01",1,8,f)!=8||!load(f)){fclose(f);return 1;}for(uint32_t i=0;i<4000;i++)if(!append(f,i,(const unsigned char *)"sample",6)){fclose(f);return 1;}for(int scan=0;scan<2;scan++){clock_t start=clock();unsigned hits=0;for(uint32_t i=0;i<2000;i++){unsigned char v[MAX];uint32_t n;hits+=(get(f,(i*7919u)%5000u,scan,v,&n)==1);}printf("%s: %u hits, %.6f CPU seconds\n",scan?"scan":"index",hits,(double)(clock()-start)/CLOCKS_PER_SEC);}return fclose(f)!=0;}
int main(int argc,char **argv){if(argc==2&&!strcmp(argv[1],"bench"))return bench();if(argc<3){fprintf(stderr,"usage: minidb init FILE | put FILE KEY VALUE | get/scan FILE KEY | bench\n");return 2;}const char *cmd=argv[1];if(!strcmp(cmd,"init")&&argc==3){FILE *f=fopen(argv[2],"wbx");if(!f)return 1;int ok=fwrite("MINIDB01",1,8,f)==8;return fclose(f)!=0||!ok;}int put=!strcmp(cmd,"put"),scan=!strcmp(cmd,"scan");if((put&&argc!=5)||(!put&&(argc!=4||(!scan&&strcmp(cmd,"get")))))return 2;uint32_t k=0;const char *p=argv[3];if(!*p)return 2;for(;*p;p++){if(*p<'0'||*p>'9'||k>(UINT32_MAX-(unsigned)(*p-'0'))/10)return 2;k=k*10+(unsigned)(*p-'0');}FILE *f=fopen(argv[2],put?"r+b":"rb");if(!f)return 1;if(!load(f)){fprintf(stderr,"invalid database\n");fclose(f);return 1;}int rc=0;if(put){size_t n=strlen(argv[4]);if(n>MAX||!append(f,k,(const unsigned char *)argv[4],(uint32_t)n)){fprintf(stderr,"insert rejected\n");rc=1;}}else{unsigned char v[MAX];uint32_t n;int r=get(f,k,scan,v,&n);if(r==1){if(fwrite(v,1,n,stdout)!=n||putchar('\n')==EOF)rc=1;}else rc=r==0?3:1;}if(fclose(f))rc=1;return rc;}
