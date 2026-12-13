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
 * register.jsp: the insurance plan dropdown comes from Billing (the service
 * that owns insurance_plans) and the form calls Patient POST
 * /api/patients/register.
 */
@WebServlet("/register")
public class RegisterServlet extends BaseServlet {

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        loadPlans(request);
        request.getRequestDispatcher("/register.jsp").forward(request, response);
    }

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        String planCode = request.getParameter("insurance_plan_code");

        JsonObject body = new JsonObject();
        body.addProperty("name", trimmed(request.getParameter("name")));
        body.addProperty("email", trimmed(request.getParameter("email")));
        body.addProperty("phone", trimmed(request.getParameter("phone")));
        body.addProperty("password", request.getParameter("password") == null
                ? "" : request.getParameter("password"));
        if (planCode != null && !planCode.trim().isEmpty()) {
            body.addProperty("insurance_plan_code", planCode.trim());
        }

        try {
            ApiClient.postObject(AppConfig.patientServiceUrl(), "/api/patients/register", body);
            response.sendRedirect(request.getContextPath() + "/login.jsp?registered=1");
        } catch (ApiException failure) {
            loadPlans(request);
            request.setAttribute("formError", failure.getMessage());
            request.getRequestDispatcher("/register.jsp").forward(request, response);
        } catch (ServiceDownException failure) {
            showServiceDown(request, response, failure);
        }
    }

    /** Loads the plan list; when Billing is down the page falls back to the fixed list. */
    private void loadPlans(HttpServletRequest request) {
        try {
            JsonArray plans = ApiClient.getArray(
                    AppConfig.billingServiceUrl(), "/api/billing/plans");
            request.setAttribute("plans", plans);
        } catch (ApiException failure) {
            request.setAttribute("plans", null);
        } catch (ServiceDownException failure) {
            log("billing unavailable while loading plans", failure);
            request.setAttribute("plans", null);
        }
    }

    private static String trimmed(String value) {
        return value == null ? "" : value.trim();
    }
}
