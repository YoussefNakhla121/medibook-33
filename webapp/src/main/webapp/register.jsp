<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ page import="com.google.gson.JsonArray" %>
<%@ page import="com.google.gson.JsonElement" %>
<%@ page import="com.google.gson.JsonObject" %>
<%
    String pageTitle = "Register";
%>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<%
    JsonArray plans = (JsonArray) request.getAttribute("plans");
    String formError = (String) request.getAttribute("formError");
%>
<div class="card">
    <h1>Create your account</h1>
    <% if (formError != null) { %>
        <div class="alert"><%= Html.escape(formError) %></div>
    <% } %>
    <form method="post" action="<%= contextPath %>/register">
        <label for="name">Full name</label>
        <input type="text" id="name" name="name" required>

        <label for="email">Email</label>
        <input type="email" id="email" name="email" required>

        <label for="phone">Mobile number</label>
        <input type="text" id="phone" name="phone" placeholder="01xxxxxxxxx" required>

        <label for="password">Password (at least 6 characters)</label>
        <input type="password" id="password" name="password" minlength="6" required>

        <label for="insurance_plan_code">Insurance plan</label>
        <select id="insurance_plan_code" name="insurance_plan_code">
            <option value="">No insurance</option>
            <% if (plans != null) {
                   for (JsonElement element : plans) {
                       JsonObject plan = element.getAsJsonObject();
                       String planCode = plan.get("plan_code").getAsString();
                       String planName = plan.get("plan_name").getAsString();
                       String percent = plan.get("coverage_percent").getAsString();
            %>
                <option value="<%= Html.escape(planCode) %>"><%= Html.escape(planName) %> (<%= Html.escape(percent) %>%)</option>
            <%     }
               } else { %>
                <option value="BASIC">Basic Health (50%)</option>
                <option value="GOLD">Gold Care (80%)</option>
                <option value="STAFF">University Staff (100%)</option>
            <% } %>
        </select>

        <p><button class="btn" type="submit">Create account</button></p>
    </form>
    <p class="muted">Already registered? <a href="<%= contextPath %>/login.jsp">Log in</a></p>
</div>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>
