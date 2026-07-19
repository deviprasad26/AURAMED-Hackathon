(function(){
  const fab=document.getElementById('aiFab');
  const panel=document.getElementById('aiPanel');
  const closeBtn=document.getElementById('aiClose');
  const newBtn=document.getElementById('aiNewChat');
  const form=document.getElementById('aiForm');
  const input=document.getElementById('aiInput');
  const messages=document.getElementById('aiMessages');
  const errorBox=document.getElementById('aiError');
  const micBtn=document.getElementById('aiMic');
  const speakToggle=document.getElementById('aiSpeakToggle');
  if(!fab||!panel)return;

  let history=[], open=false, speakReplies=true;

  /* ── Get CSRF token from cookie (works always, no form needed) ── */
  function getCsrf(){
    const m=document.cookie.match(/csrftoken=([^;]+)/);
    return m?m[1]:'';
  }

  /* ── Toggle panel ── */
  function toggle(){
    open=!open;
    panel.hidden=false;
    panel.style.opacity=open?'1':'0';
    panel.style.transform=open?'none':'translateY(12px) scale(.97)';
    panel.style.pointerEvents=open?'all':'none';
    fab.setAttribute('aria-expanded',open);
    if(open)setTimeout(()=>input.focus(),200);
  }
  fab.addEventListener('click',toggle);
  closeBtn.addEventListener('click',toggle);

  speakToggle.addEventListener('click',function(){
    speakReplies=!speakReplies;
    this.style.opacity=speakReplies?'1':'.4';
  });

  newBtn.addEventListener('click',function(){
    history=[];
    messages.innerHTML='<div class="ai-msg ai-msg-assistant"><p>New conversation. How can I help?</p></div>';
  });

  /* ── DOM helpers ── */
  function addMsg(text,role){
    const d=document.createElement('div');
    d.className='ai-msg ai-msg-'+role;
    d.innerHTML='<p>'+text.replace(/</g,'&lt;').replace(/\n/g,'<br>')+'</p>';
    messages.appendChild(d);
    messages.scrollTop=messages.scrollHeight;
  }

  function showLoader(){
    const d=document.createElement('div');
    d.className='ai-msg ai-msg-loading';
    d.id='ai-loader';
    d.innerHTML='<div class="typing-dots"><span></span><span></span><span></span></div>';
    messages.appendChild(d);
    messages.scrollTop=messages.scrollHeight;
  }

  function removeLoader(){
    const l=document.getElementById('ai-loader');
    if(l)l.remove();
  }

  /* ── Send message ── */
  async function sendMessage(text){
    text=text.trim();
    if(!text)return;
    errorBox.hidden=true;
    history.push({role:'user',content:text});
    addMsg(text,'user');
    input.value='';
    showLoader();

    try{
      const res=await fetch('/api/chat/',{
        method:'POST',
        headers:{
          'Content-Type':'application/json',
          'X-CSRFToken':getCsrf()
        },
        body:JSON.stringify({history:history})
      });

      removeLoader();

      let data;
      try{ data=await res.json(); }
      catch(e){ data={reply:'Server returned an invalid response.'}; }

      const reply=data.reply||data.error||'No response.';
      history.push({role:'assistant',content:reply});
      addMsg(reply,'assistant');

      if(speakReplies&&window.speechSynthesis){
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(new SpeechSynthesisUtterance(reply));
      }

    }catch(e){
      removeLoader();
      const msg='Network error — check your connection.';
      history.push({role:'assistant',content:msg});
      addMsg(msg,'assistant');
    }
  }

  form.addEventListener('submit',function(e){
    e.preventDefault();
    sendMessage(input.value);
  });

  input.addEventListener('keydown',function(e){
    if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();sendMessage(input.value);}
  });

  /* ── Voice input ── */
  const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
  if(SR&&micBtn){
    const rec=new SR();
    rec.continuous=false; rec.interimResults=true;
    rec.onresult=function(e){
      input.value=Array.from(e.results).map(r=>r[0].transcript).join('');
      if(e.results[e.results.length-1].isFinal){
        sendMessage(input.value);
        micBtn.classList.remove('recording');
      }
    };
    rec.onend=function(){ micBtn.classList.remove('recording'); };
    micBtn.addEventListener('click',function(){
      if(micBtn.classList.contains('recording')){rec.stop();return;}
      rec.start(); micBtn.classList.add('recording');
    });
  } else if(micBtn){
    micBtn.style.display='none';
  }

  /* ── Scroll reveal ── */
  document.querySelectorAll('.reveal').forEach(el=>{
    new IntersectionObserver((entries,obs)=>{
      entries.forEach(e=>{if(e.isIntersecting){e.target.classList.add('visible');obs.unobserve(e.target);}});
    },{threshold:.1}).observe(el);
  });

})();
