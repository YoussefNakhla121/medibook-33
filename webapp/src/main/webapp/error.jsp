<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%
    String pageTitle = "Something went wrong";
%>
<%@ include file="/WEB-INF/jspf/header.jspf" %>
<%
    String errorMessage = (String) request.getAttribute("errorMessage");
    String errorCode = (String) request.getAttribute("errorCode");
    if (errorMessage == null) {
        errorMessage = "The request could not be completed.";
    }
%>
<h1>Something went wrong</h1>

<div class="alert">
    <%= Html.escape(errorMessage) %>
</div>
<% if (errorCode != null) { %>
    <p class="muted">Error code: <%= Html.escape(errorCode) %></p>
<% } %>

<p><a class="btn ghost" href="<%= contextPath %>/doctors">Back to doctors</a>
   <a class="btn ghost" href="<%= contextPath %>/my-appointments">My appointments</a></p>
<%@ include file="/WEB-INF/jspf/footer.jspf" %>
