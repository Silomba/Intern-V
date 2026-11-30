function findCourse(db,id){return db.courses.find(c=>c.id===id)}
function findStudent(db,id){return db.students.find(s=>s.id===id)}
function enrollments(db,id){return db.registrations.filter(r=>r.course===id)}
