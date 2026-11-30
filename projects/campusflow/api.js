function handleRequest(req){
  if(req.method!=="POST") return {status:405,body:{error:"method"}};
  return register(req.db,req.student,req.course);
}
