# How do I check network connectivity for Identity Agent? And Write the Result to file.

Checking network connectivity for Identity Agent — Chapter 3 MyID Identity Agent error codes, section 3.1 Troubleshooting network connectivity (p94).

On the mobile device:
1. Check the device's Wi-Fi or network carrier settings to ensure you have connectivity.
2. Use the internet browser to ensure you can connect to an intranet website.
3. If you had connectivity but the connection was lost, this was possibly environmental — ensure you are in a place where the connection is reliable.
4. Do not turn the device's Wi-Fi connectivity on or off during an operation, as this will likely cause a connectivity issue.

On the server:
5. Try to connect from a different mobile device.
6. If this fails and all clients are failing to connect, follow your process for checking system connectivity and integrity — for example, check that the MyID system is running, that the IIS server is running, the firewall is operating correctly, and any load balancers are correctly configured.

Related notes: errors such as IA10005, IA10007 and IA10015 "SOAP request failed" point to section 3.1 (p85-86). If the error consistently occurs when provisioning with Identity Agent, there is most likely a network misconfiguration (for example with the firewall); in that case the problem is with accessing the ProcessDriver.asmx service. If an error is not listed in the table, or a remedy cannot be found, contact customer support quoting the error number and reference SUP-207 (p85).
