"""Suite E2E de Bolsillo (PWA). Uso: python3 tests/e2e.py  (sirve dist/ en :8765)."""
import asyncio, subprocess, sys, os, json, re
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL='http://localhost:8765/'
results=[]
def ok(name,cond,info=''):
    results.append((name,bool(cond),info)); print(('PASS ' if cond else 'FAIL ')+name+(' — '+str(info) if info and not cond else ''))
def money(s): return float(re.sub(r'[^0-9.\-]','',s.replace('−','-')) or 0)

async def W(pg,t=250): await pg.wait_for_timeout(t)
async def nav(pg,v):
    await pg.click('#burger'); await W(pg,300)
    g={'procesos':'proc','prestamos':'proc','inventario':'cons','movimientos':'cons','catalogos':'cat'}.get(v)
    if g and await pg.get_attribute(f'#g_{g}','aria-expanded')!='true': await pg.click(f'#g_{g}'); await W(pg,150)
    if v=='catalogos': await pg.click('#drawer [data-a=navCat][data-id=cuentas]')
    else: await pg.click(f'#drawer [data-a=nav][data-id={v}]')
    await W(pg)
async def cat(pg,k):
    await pg.click('#burger'); await W(pg,300)
    if await pg.get_attribute('#g_cat','aria-expanded')!='true': await pg.click('#g_cat'); await W(pg,150)
    await pg.click(f'#drawer [data-a=navCat][data-id={k}]'); await W(pg)
async def cuenta(pg,nombre,tipo,saldo=None,deuda=None,limite=None):
    await cat(pg,'cuentas'); await pg.click('#main [data-a=editCuenta]:not([data-id])'); await W(pg)
    await pg.fill('#f_nombre',nombre); await pg.select_option('#f_tipo',tipo); await W(pg,100)
    if saldo is not None: await pg.fill('#f_saldoInicial',saldo)
    if deuda is not None: await pg.fill('#f_deuda',deuda)
    if limite is not None: await pg.fill('#f_limite',limite)
    await pg.click('#sOk'); await W(pg)
async def categoria(pg,nombre):
    await cat(pg,'categorias'); await pg.click('#main [data-a=editSimple]'); await W(pg); await pg.fill('#f_nombre',nombre); await pg.click('#sOk'); await W(pg)
async def mov(pg,tipo,monto,concepto='',cuenta=None,destino=None,cat=None):
    await pg.click('[data-a=nuevoMov]'); await W(pg)
    await pg.click(f'#sheet label:has-text("{tipo}")')
    await pg.fill('#f_monto',str(monto))
    if concepto: await pg.fill('#f_concepto',concepto)
    if cuenta: await pg.select_option('#f_cuentaId',label=cuenta)
    if destino: await pg.select_option('#f_destinoId',label=destino)
    if cat: await pg.select_option('#f_categoriaId',label=cat)
    await pg.click('#sOk'); await W(pg)
async def saldo(pg,nombre):
    await cat(pg,'cuentas')
    return money(await pg.locator(f'#main .row:has-text("{nombre}") .amt').first.inner_text())

async def main():
    srv=subprocess.Popen([sys.executable,'-m','http.server','8765','-d',os.path.join(ROOT,'dist')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    try:
        async with async_playwright() as p:
            b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
            ctx=await b.new_context(viewport={'width':390,'height':844},accept_downloads=True,service_workers='allow')
            await ctx.route(re.compile(r'fonts\.g'),lambda r:r.abort())
            pg=await ctx.new_page(); errs=[]; dialogs=[]
            pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('dialog',lambda d:(dialogs.append(d.message),asyncio.ensure_future(d.dismiss())))
            await pg.goto(URL); await W(pg,800)
            ok('Arranca guardando en el teléfono', 'Guardado' in await pg.inner_text('#estado'))
            ok('Service worker registrado', await pg.evaluate("navigator.serviceWorker.getRegistration().then(r=>!!r)"))
            # cuentas y saldos
            for n,tp,s,d,l in [('Mercado Pago','monedero','0',None,None),('DiDi Card','credito',None,'2000','8000')]: await cuenta(pg,n,tp,s,d,l)
            for n in ['Comida','Transporte']: await categoria(pg,n)
            await nav(pg,'inicio')
            ok('Inicio sin pasos iniciales ni botón de nueva cuenta', await pg.locator('#main .steps').count()==0 and await pg.locator('#main [data-a=editCuenta]:not([data-id])').count()==0)
            ok('Sin barra inferior; menú hamburguesa con secciones', await pg.locator('nav.nav').count()==0 and await pg.locator('#drawer [data-a=nav]').count()==5 and await pg.locator('#drawer [data-a=navCat]').count()==9)
            ok('Carrusel de cuentas con navegación', await pg.locator('#accCar > button').count()==2 and await pg.locator('[data-a=accMove]').count()==2)
            await mov(pg,'Entrada',10000,'Sueldo')
            await mov(pg,'Salida',1200.50,'Despensa',cat='Comida')
            await cat(pg,'cuentas'); ok('Catálogos solo con botón Nuevo', await pg.locator('#main [data-a^=sug]').count()==0 and (await pg.inner_text('#main .btn.pri')).strip()=='Nuevo')
            await mov(pg,'Transferencia',500,'Pago DiDi',cuenta='Mercado Pago',destino='DiDi Card')
            ok('Saldo Mercado Pago = 10000 − 1200.50 − 500', abs(await saldo(pg,'Mercado Pago')-8299.5)<.01)
            ok('Deuda DiDi = 2000 − 500', abs(await saldo(pg,'DiDi Card')-1500)<.01)
            # XSS
            await mov(pg,'Salida',1,'<img src=x onerror=alert(1)>')
            await nav(pg,'movimientos')
            ok('Texto peligroso se muestra como texto', '<img src=x' in await pg.inner_text('#main') and not dialogs)
            # deshacer borrado
            n0=await pg.locator('#main [data-a=editMov]').count()
            await pg.click('#main [data-a=editMov] >> nth=0'); await W(pg); await pg.click('[data-a=sheetDel]'); await W(pg)
            n1=await pg.locator('#main [data-a=editMov]').count(); await pg.click('.tu'); await W(pg,400)
            n2=await pg.locator('#main [data-a=editMov]').count()
            ok('Borrar y deshacer movimiento', n1==n0-1 and n2==n0, (n0,n1,n2))
            # tarea con almacenable → inventario
            await nav(pg,'procesos'); await pg.click('text=Nuevo proceso'); await W(pg); await pg.fill('#f_nombre','casa'); await pg.click('#sOk'); await W(pg)
            ok('Nombre de proceso con mayúscula inicial', 'Casa' in await pg.inner_text('#main h1'))
            await pg.click('text=Nueva tarea'); await W(pg); await pg.fill('#f_titulo','arreglar puerta'); await pg.click('#sOk'); await W(pg)
            await pg.click('[data-a=editArt]:has-text("Agregar")'); await W(pg); await pg.click('#sheet label:has-text("Almacenable")')
            await pg.fill('#f_nombre','Taladro'); await pg.fill('#f_estimado','900'); await pg.click('#sOk'); await W(pg)
            await pg.click('[data-a=comprarArt]'); await W(pg); await pg.click('#sOk'); await W(pg)
            await nav(pg,'inventario'); ok('Compra almacenable entra al inventario', 'Taladro' in await pg.inner_text('#main'))
            ok('Saldo baja por la compra', abs(await saldo(pg,'Mercado Pago')-(8299.5-1-900))<.01)
            # proceso se completa solo
            await nav(pg,'procesos'); await nav(pg,'procesos'); await pg.click('text=Nuevo proceso'); await W(pg); await pg.fill('#f_nombre','Ropa'); await pg.click('#sOk'); await W(pg)
            for tt in ['Comprar hilo','Coser pantalón']:
                await pg.click('text=Nueva tarea'); await W(pg); await pg.fill('#f_titulo',tt); await pg.click('#sOk'); await W(pg); await pg.click('[data-a=backTarea]'); await W(pg)
            for i in range(2):
                await pg.click('[data-a=toggleHecha][aria-pressed=false] >> nth=0'); await W(pg)
            ok('Proceso se completa al terminar todas sus tareas', 'Proceso terminado' in await pg.inner_text('#main'))
            await pg.select_option('#fEstado','todas'); await W(pg); await pg.click('[data-a=openTarea] >> nth=0'); await W(pg); await pg.click('[data-a=editTarea][data-id]'); await W(pg)
            ok('Tarea hecha no se puede eliminar', await pg.locator('#sheet [data-a=sheetDel]').count()==0); await pg.click('#sheet [data-a=close] >> nth=0'); await W(pg); await pg.click('[data-a=backTarea]'); await W(pg)
            await pg.select_option('#fEstado','todas'); await W(pg); await pg.click('[data-a=toggleHecha] >> nth=0'); await W(pg)
            ok('Proceso se reabre si una tarea vuelve a pendiente', 'Proceso terminado' not in await pg.inner_text('#main'))
            # tienda con concepto y categoría → tarea → compra → dashboard
            await cat(pg,'conceptos'); await pg.click('#main [data-a=editConc]'); await W(pg); await pg.fill('#f_nombre','Tacos'); await pg.select_option('#f_categoriaId',label='Comida'); await pg.click('#sOk'); await W(pg)
            await cat(pg,'tiendas'); await pg.click('#main [data-a=editSimple]'); await W(pg); await pg.fill('#f_nombre','Tacos Güeros'); await pg.select_option('#f_conceptoId',label='Tacos'); await W(pg,100)
            ok('Tienda: al elegir concepto se pone su categoría', (await pg.eval_on_selector('#f_categoriaId','e=>e.selectedOptions[0].text'))=='Comida'); await pg.click('#sOk'); await W(pg)
            await nav(pg,'procesos'); await nav(pg,'procesos'); await pg.click('text=Nuevo proceso'); await W(pg); await pg.fill('#f_nombre','Cena'); await pg.fill('#f_presupuesto','200'); await pg.click('#sOk'); await W(pg)
            await pg.click('text=Nueva tarea'); await W(pg); await pg.fill('#f_titulo','Comprar tacos'); await pg.select_option('#f_tiendaId',label='Tacos Güeros'); await W(pg,100)
            ok('Tarea muestra concepto y categoría de la tienda', 'Tacos' in await pg.inner_text('#tTienda') and 'Comida' in await pg.inner_text('#tTienda')); await pg.click('#sOk'); await W(pg)
            await pg.click('[data-a=editArt]:has-text("Agregar")'); await W(pg); await pg.fill('#f_nombre','Tacos de tripa'); await pg.fill('#f_estimado','180'); await pg.click('#sOk'); await W(pg)
            await pg.click('[data-a=comprarArt]'); await W(pg)
            ok('Compra hereda tienda y categoría', (await pg.eval_on_selector('#f_tiendaId','e=>e.selectedOptions[0].text'))=='Tacos Güeros' and (await pg.eval_on_selector('#f_categoriaId','e=>e.selectedOptions[0].text'))=='Comida')
            await pg.click('#sOk'); await W(pg); await nav(pg,'inicio'); await pg.click('[data-a=gx][data-id=tiendas]'); await W(pg)
            ok('Inicio agrupa el gasto por tienda', 'Tacos Güeros' in await pg.inner_text('#main'))
            await pg.click('[data-a=gx][data-id=conceptos]'); await W(pg); ok('Inicio agrupa el gasto por concepto', 'Tacos' in await pg.inner_text('#main .bars >> nth=1'))
            # préstamo: capital vs intereses
            await nav(pg,'prestamos'); await W(pg); await pg.click('[data-a=editPrest]'); await W(pg)
            await pg.fill('#f_nombre','Préstamo DiDi'); await pg.fill('#f_monto','1200'); await pg.fill('#f_pago','120'); await pg.fill('#f_plazo','12'); await pg.click('#sOk'); await W(pg,400)
            await pg.click('[data-a=editPrest][data-id]'); await W(pg); await pg.click('#sheet [data-a=pagarPrest]'); await W(pg,400); await pg.click('#sOk'); await W(pg)
            ok('Cuota: deuda DiDi = 1500 + 1200 − 100 de capital', abs(await saldo(pg,'DiDi Card')-2600)<.01)
            # inversión
            await cuenta(pg,'GBM','inversion','5000'); await W(pg)
            await pg.click('[data-a=valorInv]'); await W(pg,400); await pg.fill('#f_valor','5300'); await pg.click('#sOk'); await W(pg)
            ok('Valor de GBM actualizado', abs(await saldo(pg,'GBM')-5300)<.01)
            # fiscal
            await cat(pg,'fiscal'); await W(pg); await pg.click('[data-a=editFiscal]'); await W(pg)
            await pg.fill('#f_nombre','Prueba'); await pg.fill('#f_rfc','MAL'); await pg.fill('#f_cp','37000'); await pg.click('#sOk'); await W(pg)
            ok('RFC inválido se rechaza', await pg.is_visible('#sheet.on'))
            await pg.fill('#f_rfc','BAPS000101AB1'); await pg.click('#sOk'); await W(pg)
            ok('RFC válido se guarda', 'BAPS000101AB1' in await pg.inner_text('#main'))
            # persistencia
            mp=await saldo(pg,'Mercado Pago'); await pg.reload(); await W(pg,900)
            ok('Datos persisten al recargar', abs(await saldo(pg,'Mercado Pago')-mp)<.01)
            # PIN
            await cat(pg,'ajustes'); await W(pg); await pg.click('[data-a=pin]'); await W(pg)
            await pg.fill('#f_p1','2580'); await pg.fill('#f_p2','2580'); await pg.click('#sOk'); await W(pg)
            pg2=await ctx.new_page(); await pg2.goto(URL); await W(pg2,900)
            locked=await pg2.is_visible('#lock.on')
            for k in '1111': await pg2.click(f'#keys [data-k="{k}"]')
            await W(pg2); bad=await pg2.inner_text('#perr')
            for k in '2580': await pg2.click(f'#keys [data-k="{k}"]')
            await W(pg2); ok('PIN bloquea, rechaza el incorrecto y abre con el correcto', locked and 'incorrecto' in bad and not await pg2.is_visible('#lock.on'))
            # sin internet
            await ctx.set_offline(True); await pg2.reload(); await W(pg2,900)
            ok('Abre sin internet', 'Bolsillo' in await pg2.title() and await pg2.locator('#main').count()==1)
            await ctx.set_offline(False); await pg2.close()
            # respaldo → restaurar en otro teléfono
            await cat(pg,'ajustes'); await W(pg)
            async with pg.expect_download() as dinfo: await pg.click('[data-a=exportar]')
            d=await dinfo.value; path=os.path.join(ROOT,'tests','respaldo.json'); await d.save_as(path)
            data=json.load(open(path)); n=sum(len(v) for v in data['datos'].values())
            ctx2=await b.new_context(viewport={'width':390,'height':844}); await ctx2.route(re.compile(r'fonts\.g'),lambda r:r.abort())
            p3=await ctx2.new_page(); await p3.goto(URL); await W(p3,800); await nav(p3,'catalogos'); await cat(p3,'ajustes'); await W(p3)
            await p3.set_input_files('#impIn',path); await W(p3,400); await p3.click('#sOk'); await W(p3,3000)
            ok('Respaldo restaurado en otro dispositivo', abs(await saldo(p3,'Mercado Pago')-mp)<.01, n)
            os.remove(path); await ctx2.close()
            ok('Sin errores de JavaScript', not errs, errs[:3])
            await b.close()
    finally:
        srv.terminate()
    f=[r for r in results if not r[1]]
    print(f'\n{len(results)-len(f)}/{len(results)} pruebas pasaron'); sys.exit(1 if f else 0)
asyncio.run(main())
