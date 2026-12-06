"""Run with Browser Use's pre-imported helpers; save each real case."""
from pathlib import Path
import json, time, shutil

OUT = Path('/home/build/.hermes/cache/scratch/nav-refresh-gap')
OUT.mkdir(exist_ok=True, parents=True)
MEASURE = r'''(() => {
 const refresh=document.querySelector('.proxy-pkgs__refresh');
 const btn=document.querySelector('.dl-opts__btn');
 if(!refresh||!btn) return {ready:false,url:location.href};
 const next=refresh.nextElementSibling, style=getComputedStyle(btn);
 const r=btn.getBoundingClientRect(),f=refresh.getBoundingClientRect(),n=next.getBoundingClientRect();
 const node=[...btn.childNodes].find(x=>x.nodeType===Node.TEXT_NODE&&x.textContent.includes('下载选项'));
 const range=document.createRange();range.selectNodeContents(node);const text=range.getBoundingClientRect();
 const svg=btn.querySelector('svg').getBoundingClientRect();
 return {ready:true,url:location.href,width:innerWidth,rootWidth:document.documentElement.scrollWidth,
 scheme:document.body.dataset.mdColorScheme,coarse:matchMedia('(pointer: coarse)').matches,
 gap:n.top-f.bottom,next:next.className,button:{width:r.width,height:r.height,font:parseFloat(style.fontSize),
 paddingLeft:parseFloat(style.paddingLeft),paddingRight:parseFloat(style.paddingRight),
 lineHeight:style.lineHeight,background:style.backgroundColor,color:style.color},
 text:{width:text.width,height:text.height,left:text.left-r.left,right:r.right-text.right},
 iconWidth:svg.width,packageRows:document.querySelectorAll('.proxy-pkgs__tablewrap tbody tr').length,
 downloadButtons:document.querySelectorAll('.dl-opts__btn').length,
 css:[...document.querySelectorAll('link[rel=stylesheet]')].map(x=>x.href).filter(x=>x.includes('/extra.'))};
})()'''

def wait_js(expression, seconds=25):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        value=js(expression)
        if value: return value
        time.sleep(.25)
    raise TimeoutError(expression[:180])

def run_cases(mode, widths, schemes, slug='openvpn-openvpn', interactions=False):
    path=OUT/(mode+'-cases.json')
    rows=json.loads(path.read_text()) if path.exists() else []
    css=(OUT/'candidate-r1.css').read_text()
    for width in widths:
        for scheme in schemes:
            key=f'{slug}:{width}:{scheme}'
            if any(x['key']==key and x['passed'] for x in rows):continue
            row={'key':key,'slug':slug,'mode':mode,'passed':False}
            try:
                cdp('Emulation.setDeviceMetricsOverride',width=width,height=900 if width>=600 else 844,deviceScaleFactor=1,mobile=width<600)
                cdp('Emulation.setTouchEmulationEnabled',enabled=width<600,maxTouchPoints=1)
                cdp('Page.bringToFront')
                cdp('Emulation.setFocusEmulationEnabled',enabled=True)
                goto_url(f'https://nav.example.com/proxies/d/{slug}/?ui=refresh-gap-{mode}-{width}-{scheme}')
                wait_for_load()
                wait_js("!!document.querySelector('.proxy-pkgs__refresh')&&!!document.querySelector('.dl-opts__btn')",45)
                js('document.body.dataset.mdColorScheme='+json.dumps(scheme))
                if mode.startswith('preview'):
                    js('(() => {const s=document.createElement("style");s.id="sizing-candidate";s.textContent='+json.dumps(css)+';document.head.append(s)})()')
                js("document.querySelector('.proxy-pkgs__refresh').scrollIntoView({block:'center',behavior:'instant'})")
                time.sleep(.75)
                data=js(MEASURE);row['metrics']=data
                errors=[]
                if data['gap']<12 or data['gap']>24:errors.append('refresh-table-gap')
                if data['button']['font']<14:errors.append('download-font-too-small')
                if max(data['button']['paddingLeft'],data['button']['paddingRight'])>14:errors.append('oversized-padding')
                minimum=44 if width<600 or data['coarse'] else 36
                if data['button']['height']<minimum-.2 or data['button']['height']>minimum+2:errors.append('button-height')
                if data['button']['width']>125:errors.append('button-too-wide')
                if data['rootWidth']>width:errors.append('page-overflow')
                if data['text']['left']<0 or data['text']['right']<0:errors.append('clipped-text')
                if data['iconWidth']<13.5:errors.append('tiny-icon')
                row['errors']=errors
                if interactions and not errors:
                    js("document.querySelector('.dl-opts__btn').scrollIntoView({block:'center',behavior:'instant'})")
                    time.sleep(.3)
                    pos=js("(() => {const r=document.querySelector('.dl-opts__btn').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()")
                    if width<600:
                        cdp('Input.dispatchTouchEvent',type='touchStart',touchPoints=[{'x':pos['x'],'y':pos['y']}])
                        cdp('Input.dispatchTouchEvent',type='touchEnd',touchPoints=[])
                    else:click_at_xy(pos['x'],pos['y'])
                    wait_js("!!document.querySelector('.dl-opts__menu:popover-open')")
                    time.sleep(.3)
                    menu=js("(() => {const m=document.querySelector('.dl-opts__menu:popover-open'),r=m.getBoundingClientRect();return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,opacity:getComputedStyle(m).opacity,links:[...m.querySelectorAll('a')].map(a=>({label:a.innerText,href:a.href})),width:innerWidth,height:innerHeight}})()")
                    row['menu']=menu
                    assert len(menu['links'])==2 and any('ghfast.top/' in x['href'] for x in menu['links']),menu
                    assert menu['left']>=7 and menu['right']<=menu['width']-7,menu
                    cdp('Input.dispatchKeyEvent',type='keyDown',key='Escape',code='Escape',windowsVirtualKeyCode=27)
                    cdp('Input.dispatchKeyEvent',type='keyUp',key='Escape',code='Escape',windowsVirtualKeyCode=27)
                    wait_js("!document.querySelector('.dl-opts__menu:popover-open')")
                    js("document.querySelector('.proxy-pkgs__refresh').scrollIntoView({block:'center',behavior:'instant'})")
                    if slug=='openvpn-openvpn':
                        before=js("document.querySelector('.proxy-pkgs__refresh')===null?false:document.querySelector('.proxy-pkgs__refresh').setAttribute('data-qa-before','1')||true")
                        pos=js("(() => {const r=document.querySelector('.proxy-pkgs__refresh').getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()")
                        click_at_xy(pos['x'],pos['y'])
                        wait_js("!!document.querySelector('.proxy-pkgs__refresh:not([data-qa-before])')&&!!document.querySelector('.dl-opts__btn')",45)
                        time.sleep(.6)
                        row['afterRefresh']=js(MEASURE)
                        assert row['afterRefresh']['gap']>=12 and row['afterRefresh']['button']['font']>=14,row['afterRefresh']
                row['passed']=not errors
                if mode!='red' and (width in [390,1440]) and slug=='openvpn-openvpn':
                    js("document.querySelector('.proxy-pkgs__refresh').scrollIntoView({block:'center',behavior:'instant'})")
                    time.sleep(.2)
                    shot=capture_screenshot();target=OUT/f'{mode}-{width}-{scheme}.png';shutil.copy2(shot,target);row['screenshot']=str(target)
            except Exception as exc:
                row['exception']=type(exc).__name__+': '+str(exc)
            rows=[x for x in rows if x['key']!=key]+[row]
            path.write_text(json.dumps(rows,ensure_ascii=False,indent=2))
            print(json.dumps(row,ensure_ascii=False))
    return rows
