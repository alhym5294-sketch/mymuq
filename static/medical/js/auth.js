window.Auth = (function(){
  const patientRegister = ({idNumber,firstName,secondName,thirdName,fourthName,country,username,password}) => {
    const existId = window.StorageLayer.findPatientByIdNumber(idNumber);
    if(existId) return false;
    const existUser = window.StorageLayer.findPatientByUsername(username);
    if(existUser) return false;
    const p = window.StorageLayer.addPatient({idNumber,firstName,secondName,thirdName,fourthName,country,username,password,records:[]});
    localStorage.setItem('sessionPatient', JSON.stringify({id:p.id,username:p.username,idNumber:p.idNumber,name:p.name}));
    return true;
  };
  const patientLogin = ({identifier,password}) => {
    const byUser = window.StorageLayer.findPatientByUsername(identifier);
    const byId = window.StorageLayer.findPatientByIdNumber(identifier);
    const p = byUser || byId;
    if(!p) return false;
    if(p.password !== password) return false;
    localStorage.setItem('sessionPatient', JSON.stringify({id:p.id,username:p.username,idNumber:p.idNumber,name:p.name}));
    return true;
  };
  const staffLogin = ({username,password}) => {
    const arr = window.StorageLayer.get('staff') || [];
    const s = arr.find(x=>x.username===username && x.password===password);
    if(!s) return false;
    if(s.active === false) return 'inactive';
    sessionStorage.setItem('sessionStaff', JSON.stringify({id:s.id,username:s.username,name:s.name,pin:s.pin,union:s.union}));
    return true;
  };
  const staffRegister = ({name,union,role,username,password,pin,active=true}) => {
    const s = window.StorageLayer.addStaff({union,name,username,password,pin,role,active});
    sessionStorage.setItem('sessionStaff', JSON.stringify({id:s.id,username:s.username,name:s.name,pin:s.pin,union:s.union}));
    return s;
  };
  const adminLogin = ({username, code, password}) => {
    const a = window.StorageLayer.findAdminByUsername(username);
    if(!a) return false;
    const entered = password || code;
    const okByCode = a.code && a.code === code;
    const okByPass = a.password && a.password === entered;
    if(!okByCode && !okByPass) return false;
    localStorage.setItem('sessionAdmin', JSON.stringify({id:a.id,username:a.username,name:a.name,union:a.union,isSuper:a.union==='all'}));
    return true;
  };
  const adminRegister = ({name,username,password,union,code}) => {
    const exist = window.StorageLayer.findAdminByUsername(username);
    if(exist) return false;
    const a = window.StorageLayer.addAdmin({name,username,password,union,code: code || window.StorageLayer.genPIN()});
    localStorage.setItem('sessionAdmin', JSON.stringify({id:a.id,username:a.username,name:a.name,union:a.union,isSuper:a.union==='all'}));
    return true;
  };
  return {patientRegister,patientLogin,staffLogin,staffRegister,adminLogin,adminRegister};
})();