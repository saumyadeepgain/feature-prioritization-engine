/* Run node dataverse.mjs < private-competition.csv > ../../web/cases/assets/retail.js
   The supplied competition file uses plain, unquoted fields. Do not use as a generic CSV parser. */
import fs from "node:fs";
function aggregate(csv) {
  const [header,...rows]=csv.trim().split(/\r?\n/).map(row=>row.split(','));
  const expected='Customer_ID,Gender,Age,City,Product_Category,Product_ID,Price,Quantity,Purchase_Date,Payment_Method,Browsing_Time_mins,Cart_Abandonment_Flag,Discount_Applied,Loyalty_Points_Earned';
  if(header.join(',')!==expected) throw Error('Unexpected input schema');
  const cubes=[{},{}], customers=new Set(), products=new Set();
  for(const row of rows) {
    if(row.length!==14||row.some(x=>!x)) throw Error('Missing or shifted column');
    const [id,gender,age,city,category,pid,price,qty,date,payment,time,flag,discount,points]=row;
    if(![age,price,qty,time,flag,discount,points].every(x=>Number.isFinite(+x)&& +x>=0)||!['0','1'].includes(flag)) throw Error('Bad measure');
    customers.add(id); products.add(pid);
    const [day,month,year]=date.split('-').map(Number);
    if(year!==2023||month<1||month>12||day<1||day>31) throw Error('Unexpected date');
    const groups=[[category,city,+time<20?'Under 20 min':+time<40?'20–39 min':'40+ min'],
                  [payment,'Q'+Math.ceil(month/3),+age<30?'18–29':+age<45?'30–44':'45+',gender]];
    groups.forEach((parts,j)=>{
      const key=parts.join('|');
      const r=cubes[j][key]??=[0,0,0,0,0,0,0];
      r[0]++; r[1]+=+flag; r[2]+=+time;
      if(+flag===0) {
        r[3]+=+qty;
        r[4]+=+price*qty;
        r[5]+=+discount;
        r[6]+=+points;
      }
    });
  }
  const tables=cubes.map(c=>Object.entries(c).map(([k,a])=>[...k.split('|'),...a.map(x=>+x.toFixed(2))]));
  if(tables.flat().some(row=>row.at(-7)<10)) throw Error('Narrow slice. Coarsen bins before exporting.');
  return {customers:customers.size,products:products.size,rows:rows.length,tables};
}
console.log('const retail='+JSON.stringify(aggregate(fs.readFileSync(0,'utf8')))+';');
