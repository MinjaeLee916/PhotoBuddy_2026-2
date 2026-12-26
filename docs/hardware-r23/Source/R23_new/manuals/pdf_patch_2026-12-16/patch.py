import pymupdf, sys, collections
FR='/tmp/r23/fonts/NanumGothic-Regular.ttf'; FB='/tmp/r23/fonts/NanumGothic-Bold.ttf'; FX='/tmp/r23/fonts/NanumGothic-ExtraBold.ttf'
FONTS={'r':('NGr',FR),'b':('NGb',FB),'x':('NGx',FX)}
def bgcolor(page, rect):
    pm=page.get_pixmap(clip=rect, dpi=144)
    c=collections.Counter(pm.pixel(x,y) for x in range(0,pm.width,2) for y in range(0,pm.height,2))
    r,g,b=c.most_common(1)[0][0][:3]; return (r/255,g/255,b/255)
class P:
    def __init__(s, page): s.p=page; s.red=[]; s.ops=[]
    def find(s, text):
        for b in s.p.get_text('dict')['blocks']:
            if b['type']!=0: continue
            for l in b['lines']:
                t=''.join(sp['text'] for sp in l['spans'])
                if text in t: return pymupdf.Rect(l['bbox']), l['spans'][0]
        raise KeyError(text)
    def line(s, old, new, w='r', color=None, size=None, maxw=None, right=None):
        r,sp=s.find(old); bg=bgcolor(s.p, r+(-1,-1,1,1))
        size=size or sp['size']; c=sp['color']; color=color or ((c>>16&255)/255,(c>>8&255)/255,(c&255)/255)
        s.red.append((r+(-0.6,-0.6,0.6,0.6),bg)); s.ops.append(('t',(('R',right) if right else r.x0),r.y1-size*0.22,new,w,size,color,maxw))
    def cover(s, rect, bg=None):
        rect=pymupdf.Rect(rect); bg=bg or bgcolor(s.p, rect); s.red.append((rect,bg)); s.ops.append(('c',rect,bg))
    def text(s, x, y, t, w='r', size=8, color=(0.13,0.13,0.13), maxw=None): s.ops.append(('t',x,y,t,w,size,color,maxw))
    def apply(s):
        for r,bg in s.red: s.p.add_redact_annot(r, fill=bg)
        s.p.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE, text=pymupdf.PDF_REDACT_TEXT_REMOVE)
        for k,f in FONTS.values(): s.p.insert_font(fontname=k, fontfile=f)
        for op in s.ops:
            if op[0]=='c': s.p.draw_rect(op[1], color=None, fill=op[2], overlay=True); continue
            _,x,y,t,w,size,color,maxw=op; name,ff=FONTS[w]
            if maxw:
                fo=pymupdf.Font(fontfile=ff)
                while fo.text_length(t, fontsize=size)>maxw and size>5.5: size-=0.2
            if isinstance(x,tuple): x=x[1]-pymupdf.Font(fontfile=ff).text_length(t, fontsize=size)
            s.p.insert_text((x,y), t, fontname=name, fontfile=ff, fontsize=size, color=color)
