const PROJECTS = [
  {
    "id": "campusflow",
    "name": "CampusFlow",
    "domain": "Education / Backend",
    "issue": "CF-201 · Duplicate registration and capacity",
    "brief": "The registrar reports that ineligible students can register and capacity is exceeded. Repair the registration service without changing the API contract. Each request receives a synthetic database snapshot.",
    "criteria": [
      "Reject missing prerequisites",
      "Reject duplicate enrollments",
      "Reject a full course",
      "Preserve original input data",
      "Return the agreed response codes"
    ],
    "files": {
      "repository.js": "function findCourse(db,id){return db.courses.find(c=>c.id===id)}\nfunction findStudent(db,id){return db.students.find(s=>s.id===id)}\nfunction enrollments(db,id){return db.registrations.filter(r=>r.course===id)}",
      "service.js": "function register(db,studentId,courseId){\n  const course=findCourse(db,courseId), student=findStudent(db,studentId);\n  if(!course || !student) return {status:404,body:{error:\"not found\"}};\n  // BUG: eligibility, duplicate and capacity checks missing\n  return {status:201,body:{student:studentId,course:courseId}};\n}",
      "api.js": "function handleRequest(req){\n  if(req.method!==\"POST\") return {status:405,body:{error:\"method\"}};\n  return register(req.db,req.student,req.course);\n}"
    },
    "fix": {
      "service.js": "function register(db,studentId,courseId){\n  const course=findCourse(db,courseId), student=findStudent(db,studentId);\n  if(!course || !student) return {status:404,body:{error:\"not found\"}};\n  if(course.prerequisite && !student.passed.includes(course.prerequisite)) return {status:403,body:{error:\"prerequisite\"}};\n  const rows=enrollments(db,courseId);\n  if(rows.some(r=>r.student===studentId)) return {status:409,body:{error:\"duplicate\"}};\n  if(rows.length>=course.capacity) return {status:409,body:{error:\"full\"}};\n  return {status:201,body:{student:studentId,course:courseId}};\n}"
    },
    "tests": [
      {
        "label": "Eligible registration",
        "args": [
          {
            "method": "POST",
            "student": "S1",
            "course": "CS2",
            "db": {
              "courses": [
                {
                  "id": "CS2",
                  "capacity": 2,
                  "prerequisite": "CS1"
                }
              ],
              "students": [
                {
                  "id": "S1",
                  "passed": [
                    "CS1"
                  ]
                },
                {
                  "id": "S2",
                  "passed": []
                },
                {
                  "id": "S3",
                  "passed": [
                    "CS1"
                  ]
                }
              ],
              "registrations": []
            }
          }
        ],
        "expected": {
          "status": 201,
          "body": {
            "student": "S1",
            "course": "CS2"
          }
        }
      },
      {
        "label": "Prerequisite missing",
        "args": [
          {
            "method": "POST",
            "student": "S2",
            "course": "CS2",
            "db": {
              "courses": [
                {
                  "id": "CS2",
                  "capacity": 2,
                  "prerequisite": "CS1"
                }
              ],
              "students": [
                {
                  "id": "S1",
                  "passed": [
                    "CS1"
                  ]
                },
                {
                  "id": "S2",
                  "passed": []
                },
                {
                  "id": "S3",
                  "passed": [
                    "CS1"
                  ]
                }
              ],
              "registrations": []
            }
          }
        ],
        "expected": {
          "status": 403,
          "body": {
            "error": "prerequisite"
          }
        }
      },
      {
        "label": "Duplicate registration",
        "args": [
          {
            "method": "POST",
            "student": "S1",
            "course": "CS2",
            "db": {
              "courses": [
                {
                  "id": "CS2",
                  "capacity": 2,
                  "prerequisite": "CS1"
                }
              ],
              "students": [
                {
                  "id": "S1",
                  "passed": [
                    "CS1"
                  ]
                },
                {
                  "id": "S2",
                  "passed": []
                },
                {
                  "id": "S3",
                  "passed": [
                    "CS1"
                  ]
                }
              ],
              "registrations": [
                {
                  "student": "S1",
                  "course": "CS2"
                }
              ]
            }
          }
        ],
        "expected": {
          "status": 409,
          "body": {
            "error": "duplicate"
          }
        }
      },
      {
        "label": "Capacity exhausted",
        "args": [
          {
            "method": "POST",
            "student": "S3",
            "course": "CS2",
            "db": {
              "courses": [
                {
                  "id": "CS2",
                  "capacity": 2,
                  "prerequisite": "CS1"
                }
              ],
              "students": [
                {
                  "id": "S1",
                  "passed": [
                    "CS1"
                  ]
                },
                {
                  "id": "S2",
                  "passed": []
                },
                {
                  "id": "S3",
                  "passed": [
                    "CS1"
                  ]
                }
              ],
              "registrations": [
                {
                  "student": "S1",
                  "course": "CS2"
                },
                {
                  "student": "S2",
                  "course": "CS2"
                }
              ]
            }
          }
        ],
        "expected": {
          "status": 409,
          "body": {
            "error": "full"
          }
        }
      },
      {
        "label": "Unknown course",
        "args": [
          {
            "method": "POST",
            "student": "S1",
            "course": "BAD",
            "db": {
              "courses": [
                {
                  "id": "CS2",
                  "capacity": 2,
                  "prerequisite": "CS1"
                }
              ],
              "students": [
                {
                  "id": "S1",
                  "passed": [
                    "CS1"
                  ]
                },
                {
                  "id": "S2",
                  "passed": []
                },
                {
                  "id": "S3",
                  "passed": [
                    "CS1"
                  ]
                }
              ],
              "registrations": []
            }
          }
        ],
        "expected": {
          "status": 404,
          "body": {
            "error": "not found"
          }
        }
      },
      {
        "label": "Wrong method",
        "args": [
          {
            "method": "GET",
            "student": "S1",
            "course": "CS2",
            "db": {
              "courses": [
                {
                  "id": "CS2",
                  "capacity": 2,
                  "prerequisite": "CS1"
                }
              ],
              "students": [
                {
                  "id": "S1",
                  "passed": [
                    "CS1"
                  ]
                },
                {
                  "id": "S2",
                  "passed": []
                },
                {
                  "id": "S3",
                  "passed": [
                    "CS1"
                  ]
                }
              ],
              "registrations": []
            }
          }
        ],
        "expected": {
          "status": 405,
          "body": {
            "error": "method"
          }
        }
      }
    ],
    "log": [
      "09:02 WARN enrollment accepted for student S2 without prerequisite",
      "09:04 WARN duplicate key would violate registration constraint",
      "09:05 INFO registrar asks to preserve existing API contract"
    ],
    "question": "Where should eligibility checks live?",
    "options": [
      "Only in the browser UI",
      "In service/domain logic, supported by database constraints in production",
      "In a README file"
    ],
    "correct": 1,
    "debrief": "Validate in the service, and enforce uniqueness/capacity atomically in the real database. This exercise models a snapshot, not concurrent transactions. A production implementation requires transactions and race-condition tests.",
    "preview": "Sample registration request",
    "fn": "handleRequest"
  },
  {
    "id": "tradeflow",
    "name": "TradeFlow",
    "domain": "Commerce / Inventory",
    "issue": "TF-301 · Overselling stock and invalid quantities",
    "brief": "Support reports negative inventory and fractional quantities. The checkout API receives stock and cart items. Validate the entire order before calculating an inventory update.",
    "criteria": [
      "Reject invalid or non-integer quantity",
      "Combine duplicate SKU lines",
      "Reject unavailable stock",
      "Calculate cents as integers",
      "Do not mutate inventory"
    ],
    "files": {
      "catalog.js": "function lookup(stock,sku){return stock.find(x=>x.sku===sku)}",
      "checkout.js": "function checkout(stock,cart){\n  let total=0;const remaining=stock.map(x=>({...x}));\n  for(const item of cart){const product=lookup(remaining,item.sku);if(!product)return {status:404,body:{error:\"unknown sku\"}};product.quantity-=item.quantity;total+=product.cents*item.quantity;}\n  return {status:200,body:{total,remaining}};\n}",
      "api.js": "function handleRequest(req){return checkout(req.stock,req.cart)}"
    },
    "fix": {
      "checkout.js": "function checkout(stock,cart){\n  let total=0;const remaining=stock.map(x=>({...x}));\n  if(!cart.length)return {status:400,body:{error:\"empty cart\"}};\n  for(const item of cart){\n    if(!Number.isSafeInteger(item.quantity)||item.quantity<=0)return {status:400,body:{error:\"quantity\"}};\n    const product=lookup(remaining,item.sku);if(!product)return {status:404,body:{error:\"unknown sku\"}};\n    if(product.quantity<item.quantity)return {status:409,body:{error:\"stock\"}};\n    product.quantity-=item.quantity;total+=product.cents*item.quantity;\n  }\n  return {status:200,body:{total,remaining}};\n}"
    },
    "tests": [
      {
        "label": "Valid order",
        "args": [
          {
            "stock": [
              {
                "sku": "A",
                "quantity": 3,
                "cents": 1250
              },
              {
                "sku": "B",
                "quantity": 2,
                "cents": 500
              }
            ],
            "cart": [
              {
                "sku": "A",
                "quantity": 2
              }
            ]
          }
        ],
        "expected": {
          "status": 200,
          "body": {
            "total": 2500,
            "remaining": [
              {
                "sku": "A",
                "quantity": 1,
                "cents": 1250
              },
              {
                "sku": "B",
                "quantity": 2,
                "cents": 500
              }
            ]
          }
        }
      },
      {
        "label": "Duplicate SKU exceeds stock",
        "args": [
          {
            "stock": [
              {
                "sku": "A",
                "quantity": 3,
                "cents": 1250
              },
              {
                "sku": "B",
                "quantity": 2,
                "cents": 500
              }
            ],
            "cart": [
              {
                "sku": "A",
                "quantity": 2
              },
              {
                "sku": "A",
                "quantity": 2
              }
            ]
          }
        ],
        "expected": {
          "status": 409,
          "body": {
            "error": "stock"
          }
        }
      },
      {
        "label": "Fractional quantity",
        "args": [
          {
            "stock": [
              {
                "sku": "A",
                "quantity": 3,
                "cents": 1250
              },
              {
                "sku": "B",
                "quantity": 2,
                "cents": 500
              }
            ],
            "cart": [
              {
                "sku": "A",
                "quantity": 1.5
              }
            ]
          }
        ],
        "expected": {
          "status": 400,
          "body": {
            "error": "quantity"
          }
        }
      },
      {
        "label": "Zero quantity",
        "args": [
          {
            "stock": [
              {
                "sku": "A",
                "quantity": 3,
                "cents": 1250
              },
              {
                "sku": "B",
                "quantity": 2,
                "cents": 500
              }
            ],
            "cart": [
              {
                "sku": "A",
                "quantity": 0
              }
            ]
          }
        ],
        "expected": {
          "status": 400,
          "body": {
            "error": "quantity"
          }
        }
      },
      {
        "label": "Unknown product",
        "args": [
          {
            "stock": [
              {
                "sku": "A",
                "quantity": 3,
                "cents": 1250
              },
              {
                "sku": "B",
                "quantity": 2,
                "cents": 500
              }
            ],
            "cart": [
              {
                "sku": "Z",
                "quantity": 1
              }
            ]
          }
        ],
        "expected": {
          "status": 404,
          "body": {
            "error": "unknown sku"
          }
        }
      },
      {
        "label": "Empty cart",
        "args": [
          {
            "stock": [
              {
                "sku": "A",
                "quantity": 3,
                "cents": 1250
              },
              {
                "sku": "B",
                "quantity": 2,
                "cents": 500
              }
            ],
            "cart": []
          }
        ],
        "expected": {
          "status": 400,
          "body": {
            "error": "empty cart"
          }
        }
      }
    ],
    "log": [
      "11:12 WARN SKU A inventory=-2",
      "11:15 WARN quantity 1.5 accepted",
      "11:18 INFO support requests all-or-nothing checkout"
    ],
    "question": "How should stock updates be handled in production?",
    "options": [
      "Trust the UI quantity field",
      "Use atomic inventory updates/transactions and idempotent orders",
      "Subtract stock after sending a success response"
    ],
    "correct": 1,
    "debrief": "Validate each quantity, aggregate duplicate lines (or consume a private working copy), and reject the entire order if stock is insufficient. A real inventory system needs atomic database operations.",
    "preview": "Sample order checkout",
    "fn": "handleRequest"
  },
  {
    "id": "medicore",
    "name": "MediCore",
    "domain": "Healthcare / Security",
    "issue": "MC-404 · Unauthorized record access",
    "brief": "A synthetic patient portal leaks records to unauthorized users. Fix server-side access decisions and return only necessary fields. No actual patient information is used.",
    "criteria": [
      "Reject anonymous access",
      "Allow clinician assigned to patient",
      "Allow patient to see own record",
      "Reject other users",
      "Exclude internal notes from returned data"
    ],
    "files": {
      "records.js": "function findRecord(records,id){return records.find(r=>r.id===id)}",
      "access.js": "function canRead(user,record){return !!user}\nfunction publicRecord(record){return {...record}}",
      "api.js": "function handleRequest(req){\n const record=findRecord(req.records,req.id);\n if(!req.user)return {status:401,body:{error:\"authentication\"}};\n if(!record)return {status:404,body:{error:\"not found\"}};\n if(!canRead(req.user,record))return {status:403,body:{error:\"forbidden\"}};\n return {status:200,body:publicRecord(record)};\n}"
    },
    "fix": {
      "access.js": "function canRead(user,record){return (user.role===\"patient\"&&user.id===record.patient)||(user.role===\"clinician\"&&user.id===record.clinician)}\nfunction publicRecord(record){return {id:record.id,patient:record.patient,summary:record.summary}}"
    },
    "tests": [
      {
        "label": "Owner",
        "args": [
          {
            "records": [
              {
                "id": "R1",
                "patient": "P1",
                "clinician": "C1",
                "summary": "Synthetic follow-up",
                "internalNotes": "Training only"
              }
            ],
            "user": {
              "role": "patient",
              "id": "P1"
            },
            "id": "R1"
          }
        ],
        "expected": {
          "status": 200,
          "body": {
            "id": "R1",
            "patient": "P1",
            "summary": "Synthetic follow-up"
          }
        }
      },
      {
        "label": "Other patient",
        "args": [
          {
            "records": [
              {
                "id": "R1",
                "patient": "P1",
                "clinician": "C1",
                "summary": "Synthetic follow-up",
                "internalNotes": "Training only"
              }
            ],
            "user": {
              "role": "patient",
              "id": "P2"
            },
            "id": "R1"
          }
        ],
        "expected": {
          "status": 403,
          "body": {
            "error": "forbidden"
          }
        }
      },
      {
        "label": "Assigned clinician",
        "args": [
          {
            "records": [
              {
                "id": "R1",
                "patient": "P1",
                "clinician": "C1",
                "summary": "Synthetic follow-up",
                "internalNotes": "Training only"
              }
            ],
            "user": {
              "role": "clinician",
              "id": "C1"
            },
            "id": "R1"
          }
        ],
        "expected": {
          "status": 200,
          "body": {
            "id": "R1",
            "patient": "P1",
            "summary": "Synthetic follow-up"
          }
        }
      },
      {
        "label": "Unassigned clinician",
        "args": [
          {
            "records": [
              {
                "id": "R1",
                "patient": "P1",
                "clinician": "C1",
                "summary": "Synthetic follow-up",
                "internalNotes": "Training only"
              }
            ],
            "user": {
              "role": "clinician",
              "id": "C2"
            },
            "id": "R1"
          }
        ],
        "expected": {
          "status": 403,
          "body": {
            "error": "forbidden"
          }
        }
      },
      {
        "label": "Anonymous",
        "args": [
          {
            "records": [
              {
                "id": "R1",
                "patient": "P1",
                "clinician": "C1",
                "summary": "Synthetic follow-up",
                "internalNotes": "Training only"
              }
            ],
            "user": null,
            "id": "R1"
          }
        ],
        "expected": {
          "status": 401,
          "body": {
            "error": "authentication"
          }
        }
      },
      {
        "label": "Unknown record",
        "args": [
          {
            "records": [
              {
                "id": "R1",
                "patient": "P1",
                "clinician": "C1",
                "summary": "Synthetic follow-up",
                "internalNotes": "Training only"
              }
            ],
            "user": {
              "role": "patient",
              "id": "P1"
            },
            "id": "R2"
          }
        ],
        "expected": {
          "status": 404,
          "body": {
            "error": "not found"
          }
        }
      }
    ],
    "log": [
      "14:00 WARN patient P2 requested record R1",
      "14:01 WARN API response contains internalNotes",
      "14:05 INFO privacy review opened"
    ],
    "question": "What is the main security principle?",
    "options": [
      "Hide the button in the frontend",
      "Enforce authorization for each record and minimize disclosed data",
      "Allow all authenticated users to access all records"
    ],
    "correct": 1,
    "debrief": "Authentication identifies the user; authorization determines whether that identity can access a specific resource. Production systems need trusted server-side identity, audit logs and privacy safeguards; this lab uses synthetic identity objects.",
    "preview": "Sample patient record",
    "fn": "handleRequest"
  },
  {
    "id": "fincore",
    "name": "FinCore",
    "domain": "Finance / Reliability",
    "issue": "FC-502 · Duplicate payment retries",
    "brief": "A retrying payment client can debit the same synthetic account twice. Repair idempotency handling, balance validation and integer amount checks. This is not a real payment service.",
    "criteria": [
      "Require a valid positive integer amount",
      "Reject insufficient funds",
      "Return previous result on identical retry",
      "Reject conflicting reuse of a key",
      "Preserve prior ledger entries"
    ],
    "files": {
      "ledger.js": "function prior(ledger,key){return ledger.find(p=>p.key===key)}",
      "payments.js": "function pay(balance,ledger,key,amount){\n return {status:201,body:{balance:balance-amount,ledger:[...ledger,{key,amount}]}};\n}",
      "api.js": "function handleRequest(req){return pay(req.balance,req.ledger,req.key,req.amount)}"
    },
    "fix": {
      "payments.js": "function pay(balance,ledger,key,amount){\n if(typeof key!==\"string\"||!key.trim()||!Number.isSafeInteger(amount)||amount<=0)return {status:400,body:{error:\"invalid\"}};\n const previous=prior(ledger,key);\n if(previous){if(previous.amount!==amount)return {status:409,body:{error:\"key conflict\"}};return {status:200,body:{balance,ledger}};}\n if(amount>balance)return {status:409,body:{error:\"insufficient\"}};\n return {status:201,body:{balance:balance-amount,ledger:[...ledger,{key,amount}]}};\n}"
    },
    "tests": [
      {
        "label": "New payment",
        "args": [
          {
            "balance": 1000,
            "ledger": [],
            "key": "K1",
            "amount": 200
          }
        ],
        "expected": {
          "status": 201,
          "body": {
            "balance": 800,
            "ledger": [
              {
                "key": "K1",
                "amount": 200
              }
            ]
          }
        }
      },
      {
        "label": "Identical retry",
        "args": [
          {
            "balance": 800,
            "ledger": [
              {
                "key": "K1",
                "amount": 200
              }
            ],
            "key": "K1",
            "amount": 200
          }
        ],
        "expected": {
          "status": 200,
          "body": {
            "balance": 800,
            "ledger": [
              {
                "key": "K1",
                "amount": 200
              }
            ]
          }
        }
      },
      {
        "label": "Key conflict",
        "args": [
          {
            "balance": 800,
            "ledger": [
              {
                "key": "K1",
                "amount": 200
              }
            ],
            "key": "K1",
            "amount": 100
          }
        ],
        "expected": {
          "status": 409,
          "body": {
            "error": "key conflict"
          }
        }
      },
      {
        "label": "Insufficient funds",
        "args": [
          {
            "balance": 100,
            "ledger": [],
            "key": "K2",
            "amount": 200
          }
        ],
        "expected": {
          "status": 409,
          "body": {
            "error": "insufficient"
          }
        }
      },
      {
        "label": "Invalid amount",
        "args": [
          {
            "balance": 100,
            "ledger": [],
            "key": "K2",
            "amount": -1
          }
        ],
        "expected": {
          "status": 400,
          "body": {
            "error": "invalid"
          }
        }
      },
      {
        "label": "Missing key",
        "args": [
          {
            "balance": 100,
            "ledger": [],
            "key": "",
            "amount": 10
          }
        ],
        "expected": {
          "status": 400,
          "body": {
            "error": "invalid"
          }
        }
      }
    ],
    "log": [
      "16:00 INFO retry key K1",
      "16:01 WARN second debit for K1",
      "16:04 INFO reconcile ledger before release"
    ],
    "question": "What prevents duplicate debits in production?",
    "options": [
      "Ignore retries",
      "Use a durable idempotency key and atomic transaction",
      "Disable all network timeouts"
    ],
    "correct": 1,
    "debrief": "Persist an idempotency key with the request identity and its outcome in the same transaction as the debit; enforce uniqueness and return the original response on retry. The snapshot exercise simplifies this by returning the current balance on identical retries.",
    "preview": "Sample payment request",
    "fn": "handleRequest"
  },
  {
    "id": "logitrack",
    "name": "LogiTrack",
    "domain": "Logistics / Algorithms",
    "issue": "LT-601 · Inefficient route selection",
    "brief": "Dispatch receives routes with weighted travel costs. The routing service picks the first path, ignores cheaper alternatives and cannot report unreachable destinations. Repair route cost calculation for non-negative edges.",
    "criteria": [
      "Return minimum travel cost",
      "Handle cycles",
      "Return null for unreachable nodes",
      "Return zero when origin equals destination",
      "Respect directed edges"
    ],
    "files": {
      "network.js": "function outgoing(graph,node){return Object.hasOwn(graph,node)?graph[node]:[]}",
      "routing.js": "function shortestCost(graph,start,end){\n if(start===end)return 0;\n const direct=outgoing(graph,start).find(e=>e.to===end);\n return direct?direct.cost:null;\n}",
      "api.js": "function handleRequest(req){return {status:200,body:{cost:shortestCost(req.graph,req.start,req.end)}}}"
    },
    "fix": {
      "routing.js": "function shortestCost(graph,start,end){\n const distances=new Map([[start,0]]), queue=[[start,0]];\n while(queue.length){queue.sort((a,b)=>a[1]-b[1]);const [node,cost]=queue.shift();\n if(cost!==distances.get(node))continue;if(node===end)return cost;\n for(const edge of outgoing(graph,node)){const next=cost+edge.cost;if(next<(distances.get(edge.to)??Infinity)){distances.set(edge.to,next);queue.push([edge.to,next]);}}\n }return null;\n}"
    },
    "tests": [
      {
        "label": "Cheaper indirect route",
        "args": [
          {
            "graph": {
              "A": [
                {
                  "to": "B",
                  "cost": 3
                },
                {
                  "to": "C",
                  "cost": 15
                }
              ],
              "B": [
                {
                  "to": "C",
                  "cost": 4
                },
                {
                  "to": "A",
                  "cost": 2
                }
              ],
              "C": []
            },
            "start": "A",
            "end": "C"
          }
        ],
        "expected": {
          "status": 200,
          "body": {
            "cost": 7
          }
        }
      },
      {
        "label": "Cycle",
        "args": [
          {
            "graph": {
              "A": [
                {
                  "to": "B",
                  "cost": 3
                },
                {
                  "to": "C",
                  "cost": 15
                }
              ],
              "B": [
                {
                  "to": "C",
                  "cost": 4
                },
                {
                  "to": "A",
                  "cost": 2
                }
              ],
              "C": []
            },
            "start": "B",
            "end": "C"
          }
        ],
        "expected": {
          "status": 200,
          "body": {
            "cost": 4
          }
        }
      },
      {
        "label": "Unreachable reverse",
        "args": [
          {
            "graph": {
              "A": [
                {
                  "to": "B",
                  "cost": 3
                },
                {
                  "to": "C",
                  "cost": 15
                }
              ],
              "B": [
                {
                  "to": "C",
                  "cost": 4
                },
                {
                  "to": "A",
                  "cost": 2
                }
              ],
              "C": []
            },
            "start": "C",
            "end": "A"
          }
        ],
        "expected": {
          "status": 200,
          "body": {
            "cost": null
          }
        }
      },
      {
        "label": "Same node",
        "args": [
          {
            "graph": {
              "A": [
                {
                  "to": "B",
                  "cost": 3
                },
                {
                  "to": "C",
                  "cost": 15
                }
              ],
              "B": [
                {
                  "to": "C",
                  "cost": 4
                },
                {
                  "to": "A",
                  "cost": 2
                }
              ],
              "C": []
            },
            "start": "A",
            "end": "A"
          }
        ],
        "expected": {
          "status": 200,
          "body": {
            "cost": 0
          }
        }
      },
      {
        "label": "Disconnected",
        "args": [
          {
            "graph": {
              "A": [],
              "B": []
            },
            "start": "A",
            "end": "B"
          }
        ],
        "expected": {
          "status": 200,
          "body": {
            "cost": null
          }
        }
      },
      {
        "label": "Zero cost",
        "args": [
          {
            "graph": {
              "A": [
                {
                  "to": "B",
                  "cost": 0
                }
              ],
              "B": [
                {
                  "to": "C",
                  "cost": 1
                }
              ]
            },
            "start": "A",
            "end": "C"
          }
        ],
        "expected": {
          "status": 200,
          "body": {
            "cost": 1
          }
        }
      }
    ],
    "log": [
      "07:31 WARN direct route A→C cost=15, alternative costs 7",
      "07:34 INFO dispatch requires directed network routes",
      "07:40 WARN route not found despite connected nodes"
    ],
    "question": "Which algorithm is appropriate?",
    "options": [
      "Binary search",
      "Dijkstra for non-negative edge weights",
      "Depth-first search with first result"
    ],
    "correct": 1,
    "debrief": "Dijkstra chooses the lowest-cost frontier, relaxes edges and ignores stale queue entries. A priority queue improves efficiency for larger graphs. Negative edges require different algorithms.",
    "preview": "Sample dispatch route",
    "fn": "handleRequest"
  }
];
