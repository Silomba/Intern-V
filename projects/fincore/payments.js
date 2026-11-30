function pay(balance,ledger,key,amount){
 return {status:201,body:{balance:balance-amount,ledger:[...ledger,{key,amount}]}};
}
