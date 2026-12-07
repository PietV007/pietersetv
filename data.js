/* TEST DATA ONLY. Everything the TV shows comes from this file. */
var DATA = {
  testData: true,
  updated: "2026-12-04 23:00",
  adminUrl: "https://claude.ai/artifact/CZZEQBZMr2q68vfJAdiWKj",
  secondsPerTab: 30,
  blankOutsideHours: false,   /* set true on the real TV */
  officeStart: "07:30", officeEnd: "17:30",
  tabs: [ {id:"today",on:true}, {id:"calendar",on:true}, {id:"powerbi",on:true}, {id:"mendix",on:true},
          {id:"deployments",on:true}, {id:"sprint",on:true}, {id:"quote",on:true}, {id:"mentors",on:true} ],
  powerbiUrl: "", mendixUrl: "",
  people: [ {name:"Alex",status:"In office"}, {name:"Sam",status:"Remote"}, {name:"Priya",status:"In office"},
            {name:"Jordan",status:"Away"}, {name:"Lee",status:"In office"}, {name:"Kim",status:"Out"} ],
  /* day = day of week, 1 Monday to 5 Friday */
  meetings: [ {day:1,time:"08:30",name:"Sprint / team meeting"}, {day:4,time:"12:15",name:"Demo Donderdag"}, {day:4,time:"16:00",name:"Fruit Ninjas check-in"} ],
  notices: [ "Visitor expected: sample visitor, Sample Co" ],
  birthdays: [ {date:"12-04",name:"Alex"}, {date:"12-18",name:"Kim"} ],
  leave: [ {name:"Priya",from:"2026-12-07",to:"2026-12-08",type:"Leave"}, {name:"Jordan",from:"2026-12-17",to:"2026-12-18",type:"Leave"},
           {name:"Sam",from:"2026-12-10",to:"2026-12-10",type:"Out"} ],
  live: [ ["Sample app A","Client A","Tue"], ["Sample app B","Client B","Thu"] ],
  coming: [ ["Sample app C","Client C","Mon 18:00"] ],
  sprint: { people:[["Alex",4,2,1],["Sam",3,1,1],["Priya",3,2,0],["Jordan",2,1,2],["Lee",2,1,1]] },
  quote: { text:"A sample quote goes here until this week's supplier adds one.", by:"Alex" },
  quoteHistory: [],
  mentors: [ {supervisor:"Sam",interns:["Intern one","Intern two"]}, {supervisor:"Priya",interns:["Intern three"]} ]
};
