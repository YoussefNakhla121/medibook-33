package eg.edu.medibook.servlet;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import eg.edu.medibook.client.ApiClient;
import eg.edu.medibook.client.ApiException;
import eg.edu.medibook.client.ServiceDownException;
import eg.edu.medibook.config.AppConfig;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;

/**
 * doctor.jsp (F1): one doctor's appointments on one date.
 *
 * <p>The appointments table has no date column, so the Appointment Service
 * gets each appointment's slot from the Doctor & Schedule Service and keeps
 * the ones on the requested date (spec section 5.6).</p>
 */
@WebServlet("/doctor")
public class DoctorDashboardServlet extends BaseServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        String doctorId = request.getParameter("doctor_id");
        String date = request.getParameter("date");
        if (doctorId != null && !doctorId.matches("\\d+")) {
            doctorId = null;
        }
        if (date != null && !date.matches("\\d{4}-\\d{2}-\\d{2}")) {
            date = null;
        }

        try {
            JsonArray doctors = ApiClient.getArray(
                    AppConfig.doctorServiceUrl(), "/api/doctors");
            request.setAttribute("doctors", doctors);
            request.setAttribute("selectedDoctorId", doctorId);
            request.setAttribute("selectedDate", date);

            if (doctorId != null) {
                StringBuilder path = new StringBuilder("/api/appointments?doctor_id=").append(doctorId);
                if (date != null) {
                    path.append("&date=").append(URLEncoder.encode(date, StandardCharsets.UTF_8));
                }
                JsonArray appointments = ApiClient.getArray(
                        AppConfig.appointmentServiceUrl(), path.toString());
                request.setAttribute("appointments", appointments);
            }

            request.getRequestDispatcher("/doctor.jsp").forward(request, response);
        } catch (ApiException failure) {
            showApiError(request, response, failure);
        } catch (ServiceDownException failure) {
            showServiceDown(request, response, failure);
        }
    }
}
