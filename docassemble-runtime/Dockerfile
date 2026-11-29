FROM jhpyle/docassemble@sha256:aaa4a57e7d06ab6ef3b4ae89bffa3747fa4a7339716b9831af55382537bd5326

COPY remove-session-files.patch /tmp/remove-session-files.patch
RUN cd /usr/share/docassemble/local3.14/lib/python3.14/site-packages/docassemble/webapp \
    && patch --fuzz=0 -p1 < /tmp/remove-session-files.patch \
    && rm /tmp/remove-session-files.patch
