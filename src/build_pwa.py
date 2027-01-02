"""Genera la versión instalable (PWA) de Bolsillo en ./dist a partir de index.html."""
import os, json, shutil, hashlib
from PIL import Image, ImageDraw, ImageFont
SRC='index.html'; OUT='dist'
os.makedirs(OUT, exist_ok=True)
h=open(SRC,encoding='utf-8').read()
ver=hashlib.sha1(h.encode()).hexdigest()[:8]
head='''<link rel="manifest" href="manifest.webmanifest">
<meta name="theme-color" content="#4338ca" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0b1020" media="(prefers-color-scheme: dark)">
<link rel="icon" href="icon-192.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Bolsillo">
'''
assert h.count('<title>Bolsillo</title>')==1
h=h.replace('<title>Bolsillo</title>','<title>Bolsillo</title>\n'+head,1)
reg='''<script>
if(!window.claude&&'serviceWorker' in navigator){addEventListener('load',()=>navigator.serviceWorker.register('sw.js').catch(e=>console.warn('SW',e)))}
</script>
</body>'''
assert h.count('</body>')==1
h=h.replace('</body>',reg,1)
open(f'{OUT}/index.html','w',encoding='utf-8').write(h)
man={"name":"Bolsillo — finanzas y tareas","short_name":"Bolsillo","description":"Tus cuentas, pagos, procesos e inventario en el teléfono.","lang":"es-MX","start_url":"./","scope":"./","display":"standalone","orientation":"portrait","background_color":"#f4f6fb","theme_color":"#4338ca","id":"./",
 "icons":[{"src":"icon-192.png","sizes":"192x192","type":"image/png"},{"src":"icon-512.png","sizes":"512x512","type":"image/png"},{"src":"icon-maskable-512.png","sizes":"512x512","type":"image/png","purpose":"maskable"}],
 "shortcuts":[{"name":"Nuevo movimiento","url":"./#nuevo","icons":[{"src":"icon-192.png","sizes":"192x192"}]},
  {"name":"Mis páginas","short_name":"Páginas","url":"./#paginas","icons":[{"src":"icon-192.png","sizes":"192x192"}]}]}
json.dump(man,open(f'{OUT}/manifest.webmanifest','w',encoding='utf-8'),ensure_ascii=False,indent=1)
sw=open('sw.template.js',encoding='utf-8').read().replace('__VER__',ver)
open(f'{OUT}/sw.js','w',encoding='utf-8').write(sw)
# íconos: cartera blanca sobre índigo
def icon(size,maskable=False,radius=True):
    S=size*4; im=Image.new('RGBA',(S,S),(0,0,0,0)); d=ImageDraw.Draw(im)
    bg=(67,56,202,255)
    if maskable or not radius: d.rectangle([0,0,S,S],fill=bg)
    else: d.rounded_rectangle([0,0,S-1,S-1],radius=int(S*.22),fill=bg)
    pad=S*(.27 if maskable else .2); x0,y0,x1,y1=pad,pad+S*.08,S-pad,S-pad-S*.04
    w=x1-x0
    d.rounded_rectangle([x0,y0-S*.06,x1-w*.18,y0+S*.06],radius=int(S*.04),fill=(165,180,252,255))
    d.rounded_rectangle([x0,y0,x1,y1],radius=int(S*.07),fill=(255,255,255,255))
    cy=(y0+y1)/2; d.rounded_rectangle([x1-w*.32,cy-S*.07,x1+S*.0,cy+S*.07],radius=int(S*.05),fill=(224,231,255,255))
    r=S*.028; d.ellipse([x1-w*.2-r,cy-r,x1-w*.2+r,cy+r],fill=bg)
    return im.resize((size,size),Image.LANCZOS)
icon(192).save(f'{OUT}/icon-192.png'); icon(512).save(f'{OUT}/icon-512.png')
icon(512,maskable=True).save(f'{OUT}/icon-maskable-512.png'); icon(180,radius=False).convert('RGB').save(f'{OUT}/apple-touch-icon.png')
open(f'{OUT}/.nojekyll','w').close()
print('ok',ver)
