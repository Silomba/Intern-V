function handleRequest(req){
 const record=findRecord(req.records,req.id);
 if(!req.user)return {status:401,body:{error:"authentication"}};
 if(!record)return {status:404,body:{error:"not found"}};
 if(!canRead(req.user,record))return {status:403,body:{error:"forbidden"}};
 return {status:200,body:publicRecord(record)};
}
