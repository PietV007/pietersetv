/* Shared by the TV page and the widget: both work out the current tab from the clock. */
var TAB_NAMES={today:"Today",calendar:"Calendar",powerbi:"Power BI",mendix:"Mendix",deployments:"Releases",sprint:"Sprint",quote:"Quote",markets:"Markets",events:"Events",cricket:"Cricket"};
function activeTabs(D,known){var a=[],i;for(i=0;i<D.tabs.length;i++)if(D.tabs[i].on&&known[D.tabs[i].id])a.push(D.tabs[i].id);return a}
function tabSeconds(D,id){var i;for(i=0;i<D.tabs.length;i++)if(D.tabs[i].id===id&&+D.tabs[i].secs>=5)return +D.tabs[i].secs;return +D.secondsPerTab>=5?+D.secondsPerTab:30}
function currentTab(D,order,now){
 var total=0,i,t;
 for(i=0;i<order.length;i++)total+=tabSeconds(D,order[i]);
 if(!total)return 0;
 t=(now.getHours()*3600+now.getMinutes()*60+now.getSeconds())%total;
 for(i=0;i<order.length;i++){t-=tabSeconds(D,order[i]);if(t<0)return i}
 return 0;
}
