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
import jakarta.servlet.http.HttpSession;

import java.io.IOException;

/** login.jsp: calls Patient POST /api/patients/login and keeps patient_id in the session. */
@WebServlet("/login")
public class LoginServlet extends BaseServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        if (sessionPatientId(request) != null) {
            response.sendRedirect(request.getContextPath() + "/doctors");
            return;
        }
        request.getRequestDispatcher("/login.jsp").forward(request, response);
    }

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        String email = request.getParameter("email");
        String password = request.getParameter("password");

        JsonObject body = new JsonObject();
        body.addProperty("email", email == null ? "" : email.trim());
        body.addProperty("password", password == null ? "" : password);

        try {
            JsonObject patient = ApiClient.postObject(
                    AppConfig.patientServiceUrl(), "/api/patients/login", body);

            HttpSession session = request.getSession(true);
            session.setAttribute(SESSION_PATIENT_ID, patient.get("patient_id").getAsInt());
            session.setAttribute(SESSION_PATIENT_NAME, patient.get("name").getAsString());
            response.sendRedirect(request.getContextPath() + "/doctors");
        } catch (ApiException failure) {
            showApiError(request, response, failure);
        } catch (ServiceDownException failure) {
            showServiceDown(request, response, failure);
        }
    }
}
