# Fragment Detective on a Hugging Face Docker Space. GitHub Actions builds the app (dotnet publish) into app/ with
# the model, the data and the results, so this image only needs the ASP.NET Core runtime.
FROM mcr.microsoft.com/dotnet/aspnet:10.0
WORKDIR /app
COPY app/ /app/
ENV ASPNETCORE_URLS=http://0.0.0.0:7860 \
    FRAGMENT_ROOT=/app \
    DOTNET_gcServer=0
EXPOSE 7860
ENTRYPOINT ["dotnet", "FragmentDetective.Web.dll"]
