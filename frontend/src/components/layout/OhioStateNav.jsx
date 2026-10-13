function OhioStateNav() {
  return (
    <nav id="osu-navbar" className="bux-osu-navbar bux-osu-nav" aria-label="Ohio State links">
      <div className="bux-osu-nav__overlay"></div>
      <div className="bux-osu-nav__wrapper">
        <div className="bux-container">
          <a className="bux-osu-nav__osu-logo-link" href="https://osu.edu" rel="noopener noreferrer">
            <span className="bux-osu-nav__logos">
              <figure className="bux-image logo-light">
                <img
                  src="https://bux.osu.edu/images/osu-logos/navbar/osu-navbar.svg"
                  alt="The Ohio State University Homepage"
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
          <div id="osu-navlinks-block">
            <button type="button" id="osu-nav-trigger" aria-controls="osu-navlinks" aria-expanded="false">
              <span className="visually-hidden">Show Links</span>
            </button>
            <ul id="osu-navlinks" aria-labelledby="osu-nav-trigger" className="bux-osu-nav__links">
              <li className="bux-osu-nav__link">
                <a className="bux-base__link" href="https://www.osu.edu/search" rel="noopener noreferrer">
                  <span className="bux-base__link__text">Search Ohio State</span>
                </a>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </nav>
  )
}

export default OhioStateNav
