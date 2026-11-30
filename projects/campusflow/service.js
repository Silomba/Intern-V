function register(db,studentId,courseId){
  const course=findCourse(db,courseId), student=findStudent(db,studentId);
  if(!course || !student) return {status:404,body:{error:"not found"}};
  // BUG: eligibility, duplicate and capacity checks missing
  return {status:201,body:{student:studentId,course:courseId}};
}
