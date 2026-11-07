const {chromium}=require('playwright'); const path=require('path');
(async()=>{const b=await chromium.launch(); const p=await b.newPage();
 await p.goto('file://'+path.resolve('pack.html')); await p.waitForLoadState('networkidle');
 await p.pdf({path:process.argv[2]||'pack.pdf',preferCSSPageSize:true,printBackground:true});
 await b.close();})();
