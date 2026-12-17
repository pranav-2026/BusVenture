document.addEventListener('DOMContentLoaded',()=>{
  document.querySelectorAll('form[data-confirm]').forEach(form=>form.addEventListener('submit',event=>{if(!confirm(form.dataset.confirm))event.preventDefault();}));
  document.querySelectorAll('input[type="date"]').forEach(input=>{if(!input.min)input.min=new Date().toISOString().slice(0,10);});

  const root=document.documentElement;
  const themeBtn=document.getElementById('theme-toggle');
  const themeIcon=document.getElementById('theme-icon');

  const savedTheme=(()=>{try{return localStorage.getItem('bv_theme_v1')}catch(e){return null}})();
  const prefersDark=window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches;
  const initialTheme=savedTheme==='dark'||savedTheme==='light'?savedTheme:(prefersDark?'dark':'light');

  function applyTheme(theme){
    root.dataset.theme=theme;
    if(themeIcon)themeIcon.textContent=theme==='dark'?'☀':'☾';
    if(themeBtn){
      themeBtn.setAttribute('aria-label',theme==='dark'?'Switch to light theme':'Switch to dark theme');
      const label=themeBtn.querySelector('.theme-label');
      if(label)label.textContent=theme==='dark'?'Light mode':'Dark mode';
    }
    try{localStorage.setItem('bv_theme_v1',theme)}catch(e){}
  }

  applyTheme(initialTheme);

  const accentMap={
    red:['#c92335','#a91d2c'],
    blue:['#2463b5','#174b91'],
    violet:['#7651b5','#56378d'],
    green:['#16845d','#106544']
  };

  let accent=root.dataset.accent||'';
  try{if(!accent)accent=localStorage.getItem('bv_accent_v1')||''}catch(e){}
  if(!accent||!(accent in accentMap))accent='red';

  const colors=accentMap[accent];
  root.style.setProperty('--primary-red',colors[0]);
  root.style.setProperty('--primary-red-dark',colors[1]);
  root.style.setProperty('--primary-red-glow',colors[0]+'75');
  root.style.setProperty('--primary-red-bright',accent==='red'?'#ff465a':colors[0]);

  themeBtn?.addEventListener('click',()=>applyTheme(root.dataset.theme==='dark'?'light':'dark'));

  document.querySelectorAll('.accent-choice').forEach(choice=>{
    choice.addEventListener('click',()=>{
      const newAccent=choice.dataset.accent;
      if(!(newAccent in accentMap))return;
      const newColors=accentMap[newAccent];
      root.style.setProperty('--primary-red',newColors[0]);
      root.style.setProperty('--primary-red-dark',newColors[1]);
      root.style.setProperty('--primary-red-glow',newColors[0]+'75');
      root.style.setProperty('--primary-red-bright',newAccent==='red'?'#ff465a':newColors[0]);
      root.dataset.accent=newAccent;
      try{localStorage.setItem('bv_accent_v1',newAccent)}catch(e){}
      document.querySelectorAll('.accent-choice').forEach(c=>c.classList.toggle('selected',c.dataset.accent===newAccent));
    });
  });

  document.querySelectorAll('.input-wrapper input').forEach(input=>{
    input.addEventListener('focus',()=>input.parentElement.classList.add('focused'));
    input.addEventListener('blur',()=>input.parentElement.classList.remove('focused'));
  });

  const otpForm=document.getElementById('otp-form');
  if(otpForm){
    const inputs=otpForm.querySelectorAll('.otp-input-field');
    const boxesContainer=document.getElementById('otp-boxes');
    const errorEl=document.getElementById('otp-error');
    const submitBtn=document.getElementById('otp-submit');
    const resendBtn=document.getElementById('otp-resend');
    const timerEl=document.getElementById('otp-timer');
    const finalTick=otpForm.querySelector('.final-tick');

    let resendTimer=60;
    let resendInterval=null;

    function startResendTimer(){
      resendBtn.disabled=true;
      resendTimer=60;
      timerEl.textContent=resendTimer;
      resendInterval=setInterval(()=>{
        resendTimer--;
        timerEl.textContent=resendTimer;
        if(resendTimer<=0){
          clearInterval(resendInterval);
          resendBtn.disabled=false;
          resendBtn.innerHTML='<span>Resend code</span>';
        }
      },1000);
    }

    inputs.forEach((input,index)=>{
      input.addEventListener('input',(e)=>{
        const value=e.target.value;
        if(!/^\d$/.test(value)){
          e.target.value='';
          return;
        }
        e.target.classList.add('is-filled');
        const slot=e.target.closest('.otp-input-slot');
        slot.classList.add('is-filled');
        if(index<inputs.length-1){
          inputs[index+1].focus();
        }else{
          checkAllFilled();
        }
      });
      input.addEventListener('keydown',(e)=>{
        if(e.key==='Backspace' && !e.target.value && index>0){
          inputs[index-1].focus();
        }
      });
      input.addEventListener('paste',(e)=>{
        e.preventDefault();
        const pasteData=e.clipboardData.getData('text');
        if(/^\d{6}$/.test(pasteData)){
          pasteData.split('').forEach((digit,i)=>{
            if(inputs[i]){
              inputs[i].value=digit;
              inputs[i].classList.add('is-filled');
              inputs[i].closest('.otp-input-slot').classList.add('is-filled');
            }
          });
          checkAllFilled();
        }
      });
    });

    function checkAllFilled(){
      const allFilled=Array.from(inputs).every(i=>i.value.length===1);
      if(allFilled){
        boxesContainer.classList.add('is-complete');
        submitBtn.classList.add('is-verified');
        submitBtn.querySelector('span').textContent='Verified';
        finalTick.style.opacity='1';
        finalTick.style.transform='translate(-50%,-50%) scale(1)';
      }
    }

    otpForm.addEventListener('submit',async(e)=>{
      e.preventDefault();
      const otp=Array.from(inputs).map(i=>i.value).join('');
      if(otp.length!==6){
        showError('Please enter the complete 6-digit code');
        return;
      }
      submitBtn.disabled=true;
      submitBtn.querySelector('span').textContent='Verifying...';
      submitBtn.querySelector('.otp-spinner').hidden=false;

      try{
        const res=await fetch(otpForm.action,{method:'POST',body:new FormData(otpForm)});
        if(res.redirected){
          window.location.href=res.url;
        }else if(res.ok){
          boxesContainer.classList.add('is-complete');
          submitBtn.classList.add('is-verified');
          submitBtn.querySelector('span').textContent='Verified';
          finalTick.style.opacity='1';
          finalTick.style.transform='translate(-50%,-50%) scale(1)';
          setTimeout(()=>window.location.href='{{ url_for("passenger.dashboard") }}',1500);
        }else{
          boxesContainer.classList.add('has-error');
          showError('Invalid code. Please try again.');
          submitBtn.disabled=false;
          submitBtn.querySelector('span').textContent='Verify';
          submitBtn.querySelector('.otp-spinner').hidden=true;
          submitBtn.classList.remove('is-verified');
          boxesContainer.classList.remove('is-complete');
        }
      }catch(err){
        showError('Something went wrong. Please try again.');
        submitBtn.disabled=false;
        submitBtn.querySelector('span').textContent='Verify';
        submitBtn.querySelector('.otp-spinner').hidden=true;
      }
    });

    function showError(msg){
      errorEl.textContent=msg;
      errorEl.hidden=false;
      boxesContainer.classList.add('has-error');
      setTimeout(()=>{
        boxesContainer.classList.remove('has-error');
        errorEl.hidden=true;
      },3000);
    }

    resendBtn.addEventListener('click',()=>{
      startResendTimer();
      fetch('{{ url_for("auth.resend_otp") }}',{method:'POST',headers:{'X-Requested-With':'XMLHttpRequest'}}).catch(()=>{});
    });

    startResendTimer();
    inputs[0].focus();
  }

  const paymentForm=document.getElementById('payment-form');
  if(paymentForm){
    const cardInner=document.getElementById('card3d');
    const flipBtn=document.getElementById('flip-card');
    const cardNumberInput=paymentForm.querySelector('input[name="card_number"]');
    const cardNumberDisplay=document.getElementById('card-number-display');
    const cardHolderInput=paymentForm.querySelector('input[name="cardholder_name"]');
    const cardHolderDisplay=document.getElementById('card-holder');
    const expiryInput=paymentForm.querySelector('input[name="expiry"]');
    const cardExpiryDisplay=document.getElementById('card-expiry');
    const cvvInput=paymentForm.querySelector('input[name="cvv"]');
    const cvvStrip=document.getElementById('cvv-strip');
    const cardTypeIndicator=document.getElementById('card-type');
    const payBtn=document.getElementById('pay-btn');
    const processingBorder=document.getElementById('processing-border');
    const successBorder=document.getElementById('success-border');

    flipBtn?.addEventListener('click',()=>{
      cardInner.classList.toggle('is-flipped');
      flipBtn.querySelector('span').textContent=cardInner.classList.contains('is-flipped')?'View Front':'View CVV';
    });

    function formatCardNumber(value){
      const digits=value.replace(/\D/g,'').slice(0,16);
      const groups=digits.match(/.{1,4}/g)||[];
      return groups.join(' ');
    }

    function detectCardType(number){
      const clean=number.replace(/\s/g,'');
      if(/^4/.test(clean))return 'VISA';
      if(/^5[1-5]/.test(clean))return 'MASTERCARD';
      if(/^3[47]/.test(clean))return 'AMEX';
      if(/^6/.test(clean))return 'DISCOVER';
      return '';
    }

    cardNumberInput?.addEventListener('input',(e)=>{
      const formatted=formatCardNumber(e.target.value);
      e.target.value=formatted;
      const type=detectCardType(formatted);
      cardTypeIndicator.textContent=type;
      cardNumberDisplay.textContent=formatted||'•••• •••• •••• 1234';
    });

    cardHolderInput?.addEventListener('input',(e)=>{
      cardHolderDisplay.textContent=e.target.value.toUpperCase()||'PASSENGER NAME';
    });

    expiryInput?.addEventListener('input',(e)=>{
      let value=e.target.value.replace(/\D/g,'').slice(0,4);
      if(value.length>=3)value=value.slice(0,2)+'/'+value.slice(2);
      e.target.value=value;
      cardExpiryDisplay.textContent=value||'MM/YY';
    });

    cvvInput?.addEventListener('input',(e)=>{
      e.target.value=e.target.value.replace(/\D/g,'').slice(0,4);
      cvvStrip.textContent=e.target.value||'•••';
    });

    paymentForm.addEventListener('submit',async(e)=>{
      e.preventDefault();
      const cardNumber=cardNumberInput.value.replace(/\s/g,'');
      if(cardNumber.length<15){
        alert('Please enter a valid card number');
        return;
      }
      payBtn.disabled=true;
      payBtn.querySelector('span').textContent='Processing...';
      processingBorder.classList.add('active');

      try{
        const res=await fetch(paymentForm.action,{method:'POST',body:new FormData(paymentForm)});
        if(res.redirected){
          window.location.href=res.url;
        }else if(res.ok){
          processingBorder.classList.remove('active');
          successBorder.classList.add('active');
          cardInner.classList.add('is-success');
          payBtn.querySelector('span').textContent='Paid!';
          payBtn.style.background='linear-gradient(135deg,#10b981,#34d399)';
          setTimeout(()=>window.location.href='{{ url_for("passenger.dashboard") }}',2000);
        }else{
          throw new Error('Payment failed');
        }
      }catch(err){
        processingBorder.classList.remove('active');
        payBtn.disabled=false;
        payBtn.querySelector('span').textContent='Pay ₹{{ '%.2f'|format(booking.total) }}';
        alert('Payment failed. Please try again.');
      }
    });
  }

  const sidebar=document.querySelector('.gs');
  if(sidebar){
    const collapseBtn=sidebar.querySelector('.gs-collapse');
    const profileBtn=sidebar.querySelector('.gs-profile-btn');
    const profileMenu=sidebar.querySelector('#profile-menu');
    let expanded=true;

    function toggleSidebar(){
      expanded=!expanded;
      sidebar.dataset.expanded=expanded;
      collapseBtn.setAttribute('aria-expanded',expanded);
      collapseBtn.querySelector('svg').style.transform=expanded?'none':'rotate(180deg)';
    }

    collapseBtn?.addEventListener('click',toggleSidebar);

    profileBtn?.addEventListener('click',(e)=>{
      e.stopPropagation();
      const isOpen=profileBtn.getAttribute('aria-expanded')==='true';
      profileBtn.setAttribute('aria-expanded',!isOpen);
      profileMenu.style.display=isOpen?'none':'block';
    });

    document.addEventListener('click',(e)=>{
      if(!sidebar.contains(e.target)){
        profileBtn?.setAttribute('aria-expanded','false');
        profileMenu.style.display='none';
      }
    });

    const analyticsItem=sidebar.querySelector('#analytics-sub');
    const analyticsTrigger=sidebar.querySelector('a[href*="analytics"]');
    analyticsTrigger?.addEventListener('click',(e)=>{
      if(window.innerWidth>1040){
        e.preventDefault();
        analyticsItem.classList.toggle('is-open');
        analyticsTrigger.querySelector('.gs-chev').classList.toggle('is-open');
      }
    });

    const exportItem=sidebar.querySelector('#export-sub');
    const exportTrigger=sidebar.querySelector('a[href*="export_logs"]');
    exportTrigger?.addEventListener('click',(e)=>{
      if(window.innerWidth>1040){
        e.preventDefault();
        exportItem.classList.toggle('is-open');
        exportTrigger.querySelector('.gs-chev').classList.toggle('is-open');
      }
    });
  }
});