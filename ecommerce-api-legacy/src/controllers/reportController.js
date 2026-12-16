const { PAYMENT_STATUS } = require('../config/constants');

const UNKNOWN_STUDENT = 'Unknown';

class ReportController {
    constructor({ enrollmentModel }) {
        this.enrollmentModel = enrollmentModel;
    }

    async financialReport() {
        const rows = await this.enrollmentModel.listCourseEnrollments();
        const courses = new Map();

        for (const row of rows) {
            if (!courses.has(row.course_id)) {
                courses.set(row.course_id, { course: row.course_title, revenue: 0, students: [] });
            }
            if (row.enrollment_id === null) continue;

            const courseData = courses.get(row.course_id);
            if (row.payment_status === PAYMENT_STATUS.PAID) courseData.revenue += row.payment_amount;
            courseData.students.push({
                student: row.user_name || UNKNOWN_STUDENT,
                paid: row.payment_amount || 0,
            });
        }

        return [...courses.values()];
    }
}

module.exports = ReportController;
