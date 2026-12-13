<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%
    String pageTitle = "Log in";
%>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<%
    if (session.getAttribute("patient_id") != null) {
        response.sendRedirect(contextPath + "/doctors");
        return;
    }
%>
<div class="card">
    <h1>Log in</h1>
    <% if ("1".equals(request.getParameter("registered"))) { %>
        <div class="ok">Your account was created. Log in to book an appointment.</div>
    <% } %>
    <form method="post" action="<%= contextPath %>/login">
        <label for="email">Email</label>
        <input type="email" id="email" name="email" required autofocus>

        <label for="password">Password</label>
        <input type="password" id="password" name="password" required>

        <p><button class="btn" type="submit">Log in</button></p>
    </form>
    <p class="muted">No account yet? <a href="<%= contextPath %>/register">Register</a></p>
</div>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>
