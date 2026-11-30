function shortestCost(graph,start,end){
 if(start===end)return 0;
 const direct=outgoing(graph,start).find(e=>e.to===end);
 return direct?direct.cost:null;
}
