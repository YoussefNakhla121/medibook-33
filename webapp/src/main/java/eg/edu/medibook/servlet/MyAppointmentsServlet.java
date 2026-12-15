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

/**
 * my-appointments.jsp: the logged-in patient's appointments, from Patient
 * GET /api/patients/{id}/appointments (spec section 5.2), which asks the
 * Appointment Service for the list and the Doctor & Schedule Service for the
 * date and time of each slot.
 */
@WebServlet("/my-appointments")
public class MyAppointmentsServlet extends BaseServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        Integer patientId = sessionPatientId(request);
        if (patientId == null) {
            response.sendRedirect(request.getContextPath() + "/login.jsp");
            return;
        }

        try {
            JsonObject body = ApiClient.getObject(
                    AppConfig.patientServiceUrl(),
                    "/api/patients/" + patientId + "/appointments");

            JsonObject patient = body.getAsJsonObject("patient");
            JsonArray appointments = body.has("appointments") && !body.get("appointments").isJsonNull()
                    ? body.getAsJsonArray("appointments")
                    : new JsonArray();

            request.setAttribute("patient", patient);
            request.setAttribute("appointments", appointments);
            request.getRequestDispatcher("/my-appointments.jsp").forward(request, response);
        } catch (ApiException failure) {
            showApiError(request, response, failure);
        } catch (ServiceDownException failure) {
            showServiceDown(request, response, failure);
        }
    }
}
