function OhioStateNav() {
  return (
    <nav id="osu-navbar" className="bux-osu-navbar bux-osu-nav" aria-label="Ohio State links">
      <div className="bux-osu-nav__overlay"></div>
      <div className="bux-osu-nav__wrapper">
        <div className="bux-container">
          <a aria-label="The Ohio State University homepage" className="bux-osu-nav__osu-logo-link" href="https://osu.edu">
            <span className="bux-osu-nav__logos">
              <figure className="bux-image logo-light">
                <img
                  src="https://bux.osu.edu/images/osu-logos/navbar/osu-navbar.svg"
                  alt=""
                  height="50"
                />
              </figure>
              <figure className="bux-image logo-dark">
                <img
                  src="https://bux.osu.edu/images/osu-logos/navbar/osu-navbar-white.svg"
                  alt=""
                  height="50"
                />
              </figure>
            </span>
          </a>
          <a className="autodoc-osu-search" href="https://www.osu.edu/search">Search Ohio State</a>
        </div>
      </div>
    </nav>
  )
}

export default OhioStateNav
