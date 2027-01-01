'use strict';
(()=>{
  const study=document.getElementById('live-study');
  const button=document.getElementById('analyze');
  const cancel=document.getElementById('cancel');
  const status=document.getElementById('analysis-status');
  const open=document.getElementById('open-result');
  const resultId=document.currentScript.dataset.result;
  const resultSummary=document.getElementById('result-summary');
  const labelPrevious=()=>{if(resultSummary&&resultSummary.textContent.startsWith('Current run:'))resultSummary.textContent=resultSummary.textContent.replace('Current run:','Previous run:')};
  let pending=null, timer=null, canceling=false;
  const poll=async()=>{
    clearTimeout(timer);
    try{
      const res=await fetch('/status',{cache:'no-store'});
      if(!res.ok)throw Error('Status unavailable');
      const data=await res.json();
      open.hidden=true;
      if(resultId&&data.id!==resultId)labelPrevious();
      const busy=data.state==='running'||data.state==='cancelling';
      if(busy&&resultId&&data.case===study.value&&data.id!==resultId){
        location.replace('/?case='+encodeURIComponent(study.value));return;
      }
      cancel.hidden=!(busy&&data.case===study.value);
      cancel.disabled=canceling||data.state==='cancelling';
      button.disabled=busy; study.disabled=busy;
      if(busy){
        status.textContent=data.case+': '+data.stage+' · '+Math.floor(data.elapsed_s)+'s elapsed';
        if(data.case===study.value)pending=data.id;
        timer=setTimeout(poll,1000);
      }else if(data.state==='complete'&&data.case===study.value){
        if(pending===data.id && resultId!==data.id){
          location.assign('/result?id='+encodeURIComponent(data.id));return;
        }
        status.textContent='Locally computed · '+data.elapsed_s+'s';
        if(resultId!==data.id){
          open.href='/result?id='+encodeURIComponent(data.id);open.hidden=false;
        }
        pending=null;
      }else if((data.state==='error'||data.state==='cancelled')&&data.case===study.value){
        status.textContent=data.stage;pending=null;
      }else{
        status.textContent=resultId?'Locally computed (previous run)':'Ready to analyze a fixed research sample';
        pending=null;
      }
    }catch{
      status.textContent='Local server not responding. Reconnect to resume.';
      button.disabled=true;study.disabled=true;cancel.hidden=true;timer=setTimeout(poll,2000);
    }
  };
  study.onchange=()=>location.assign('/?case='+encodeURIComponent(study.value));
  button.onclick=async()=>{
    button.disabled=true;study.disabled=true;open.hidden=true;
    status.textContent='Requesting local analysis…';cancel.hidden=true;
    try{
      const res=await fetch('/analyze',{method:'POST',headers:{'Content-Type':'application/json'},
                                      body:JSON.stringify({case:study.value})});
      const data=await res.json();
      if(res.status===202){pending=data.id;if(resultId){labelPrevious();location.replace('/?case='+encodeURIComponent(study.value));return;}await poll();}
      else if(res.status===409){await poll();}
      else {status.textContent=data.error||'Could not start analysis.';button.disabled=false;study.disabled=false;}
    }catch{await poll();}
  };
  cancel.onclick=async()=>{
    if(!pending||canceling)return;
    canceling=true;cancel.disabled=true;
    status.textContent='Stopping local analysis…';
    try{
      await fetch('/cancel',{method:'POST',headers:{'Content-Type':'application/json'},
                             body:JSON.stringify({id:pending})});
    }catch{
      // A failed cancel request is not a cancellation. Poll authoritative status.
    }finally{
      canceling=false;await poll();
    }
  };
  poll();
})();
