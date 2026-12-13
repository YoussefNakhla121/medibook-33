package eg.edu.medibook.servlet;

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
 * book.jsp: the booking summary and the price breakdown, from Billing
 * POST /api/billing/quote before the patient confirms.
 */
@WebServlet("/book")
public class QuoteServlet extends BaseServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {

        Integer patientId = sessionPatientId(request);
        String doctorId = request.getParameter("doctor_id");
        String slotId = request.getParameter("slot_id");

        if (patientId == null) {
            response.sendRedirect(request.getContextPath() + "/login.jsp");
            return;
        }
        if (doctorId == null || !doctorId.matches("\\d+")
                || slotId == null || !slotId.matches("\\d+")) {
            showError(request, response, "VALIDATION_ERROR", "Please pick a doctor and a slot first");
            return;
        }

        JsonObject body = new JsonObject();
        body.addProperty("patient_id", patientId);
        body.addProperty("doctor_id", Integer.parseInt(doctorId));

        try {
            JsonObject quote = ApiClient.postObject(
                    AppConfig.billingServiceUrl(), "/api/billing/quote", body);
            JsonObject doctor = ApiClient.getObject(
                    AppConfig.doctorServiceUrl(), "/api/doctors/" + doctorId);
            JsonObject slot = ApiClient.getObject(
                    AppConfig.doctorServiceUrl(), "/api/slots/" + slotId);

            request.setAttribute("quote", quote);
            request.setAttribute("doctor", doctor);
            request.setAttribute("slot", slot);
            request.getRequestDispatcher("/book.jsp").forward(request, response);
        } catch (ApiException failure) {
            showApiError(request, response, failure);
        } catch (ServiceDownException failure) {
            showServiceDown(request, response, failure);
        }
    }
}
