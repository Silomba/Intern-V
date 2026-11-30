function checkout(stock,cart){
  let total=0;const remaining=stock.map(x=>({...x}));
  for(const item of cart){const product=lookup(remaining,item.sku);if(!product)return {status:404,body:{error:"unknown sku"}};product.quantity-=item.quantity;total+=product.cents*item.quantity;}
  return {status:200,body:{total,remaining}};
}
